"""Jamia Ghosia Rizvia portal backend.

Adapted from the "Love" functional website package (single-file WSGI app,
Python standard library only). Two integration changes, everything else —
routes, admin UI, validation, CSRF, tracking codes — is the package's own
logic:

1. Storage: the package persisted to a local SQLite file, which does not
   survive Render free-tier restarts. Storage now lives in the user's
   existing Supabase project (Postgres) in the generic key/value table
   `wa_panel_store` — the same pattern the user's WhatsApp panel already
   uses in production — under keys prefixed `jamia:` (env JAMIA_KV_PREFIX).
   SUPABASE_URL / SUPABASE_SERVICE_KEY come from the environment only.

2. A small JSON API for the separate static public site
   (JAMIA_SITE_ORIGIN): POST /api/submit/<kind> and GET /api/notices,
   guarded by an exact Origin check, the same honeypot and rate limits.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import json
import mimetypes
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.cookies import SimpleCookie
from pathlib import Path
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parent / "public"
PAGES = {"/": "index.html", **{"/"+s+".html": s+".html" for s in (
    "index", "about", "departments", "admissions", "darul-ifta", "contact")}}
ASSET = re.compile(r"^/(?:[a-z-]+\.(?:css|js)|(?:assets|fonts)/[a-z0-9._-]+)$")
KINDS = {"admissions": "داخلہ درخواستیں", "ifta": "دارالافتاء کے سوالات", "contact": "رابطے کے پیغامات"}
TARGETS = {"admissions": "/admissions.html", "ifta": "/darul-ifta.html", "contact": "/contact.html"}
STATUSES = {"received": "موصول", "review": "زیرِ جائزہ", "answered": "جواب تیار", "closed": "مکمل"}
IFTA_CATS = ["عقائد و ایمانیات", "عبادات", "نماز", "روزہ", "زکوٰۃ", "حج و عمرہ", "نکاح و طلاق",
             "معاملات و تجارت", "وراثت", "معاشرت و اخلاق", "خواتین کے مسائل"]
FIELDS = {
    "admissions": [
        ("name", "طالب علم کا نام", "text", 100, True),
        ("father", "والد کا نام", "text", 100, False),
        ("age", "عمر", "text", 10, False),
        ("contact", "موبائل نمبر", "tel", 30, True),
        ("program", "شعبہ", ["درسِ نظامی", "حفظِ قرآن", "ناظرہ قرآن", "تجوید و قراءت", "عربی زبان و ادب", "تخصص فی الفقہ"], 90, True),
        ("previous", "سابقہ تعلیم", "text", 300, False),
        ("message", "پیغام (اختیاری)", "textarea", 1200, False)],
    "ifta": [
        ("name", "نام (اختیاری)", "text", 100, False),
        ("phone", "موبائل نمبر (اختیاری)", "tel", 30, False),
        ("cat", "موضوع", IFTA_CATS, 90, False),
        ("title", "سوال کا عنوان", "text", 140, True),
        ("message", "سوال (شناختی یا غیر ضروری ذاتی معلومات نہ لکھیں)", "textarea", 3500, True)],
    "contact": [
        ("name", "نام", "text", 100, True),
        ("contact", "موبائل / ای میل", "text", 120, False),
        ("message", "پیغام", "textarea", 2500, True)],
}
CONTENT = {"home": "سرورق: اہم پیغام", "admissions": "داخلہ: تازہ ہدایات", "ifta": "دارالافتاء: دفتری ہدایات", "contact": "رابطہ: دفتری اطلاع"}

def esc(x):
    return html.escape(str(x), quote=True)
def ts():
    return int(time.time())
def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()
def new_id():
    return int(time.time()*1_000_000)

# ---------------------------------------------------------------- storage
class Store:
    """Key/value storage on Supabase PostgREST (table wa_panel_store).

    Layout under the configured prefix (default "jamia:"):
      sub:<id>      submission record (JSON)
      track:<hash>  tracking-code index {"id": ...}
      ann:<id>      announcement record (JSON)
      content:<f>   office content block {"body": ...}
      session:<h>   admin session {"expires_at": ...}
      rate:<b>:<w>  rate-limit counter {"n": ...}
    """
    def __init__(self):
        self.base = os.environ.get("SUPABASE_URL", "").rstrip("/")
        self.key = os.environ.get("SUPABASE_SERVICE_KEY", "")
        self.prefix = os.environ.get("JAMIA_KV_PREFIX", "jamia:")
        if not self.base or not self.key:
            raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_KEY not set")

    def _call(self, method, query, body=None, prefer=None):
        url = self.base + "/rest/v1/wa_panel_store" + query
        data = json.dumps(body).encode() if body is not None else None
        last = None
        for attempt in range(5):
            req = urllib.request.Request(url, data=data, method=method)
            req.add_header("apikey", self.key)
            req.add_header("Authorization", "Bearer " + self.key)
            if data is not None:
                req.add_header("Content-Type", "application/json")
            if prefer:
                req.add_header("Prefer", prefer)
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    raw = resp.read().decode()
                    return json.loads(raw) if raw else None
            except urllib.error.HTTPError as e:
                if e.code < 500 and e.code != 429:
                    raise
                last = e
            except Exception as e:  # transient network/proxy hiccups
                last = e
            time.sleep(0.5 * (attempt + 1))
        raise last

    def _q(self, s):
        return urllib.parse.quote(s, safe="")

    def get(self, suffix):
        rows = self._call("GET", "?key=eq." + self._q(self.prefix+suffix) + "&select=value")
        return rows[0]["value"] if rows else None

    def put(self, suffix, value):
        self._call("POST", "", body=[{"key": self.prefix+suffix, "value": value,
                                      "updated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}],
                   prefer="resolution=merge-duplicates,return=minimal")

    def remove(self, suffix):
        self._call("DELETE", "?key=eq." + self._q(self.prefix+suffix), prefer="return=minimal")

    def list_suffix(self, sub, limit=400):
        rows = self._call("GET", "?key=like." + self._q(self.prefix+sub+"*") +
                          "&select=key,value&order=key.desc&limit=" + str(limit)) or []
        out = []
        for r in rows:
            try:
                out.append((int(r["key"].rsplit(":", 1)[1]), r["value"]))
            except Exception:
                continue
        out.sort(key=lambda x: x[0], reverse=True)
        return out

    # -- submissions
    def insert_submission(self, kind, payload, tracking_hash):
        i = new_id()
        self.put(f"sub:{i}", {"kind": kind, "payload": payload, "tracking_hash": tracking_hash,
                              "status": "received", "reply": "", "created_at": ts()})
        # Hash gets its own key: a JSONB content filter would full-scan the
        # shared store table and time out; a key lookup is instant.
        self.put(f"track:{tracking_hash}", {"id": i})
        return i

    def submission_by_hash(self, h):
        ref = self.get(f"track:{h}")
        if not ref:
            return None
        return self.get_submission(int(ref["id"]))

    def list_submissions(self, kind, before, limit):
        out = []
        for i, v in self.list_suffix("sub:"):
            if v.get("kind") == kind and i < before:
                v = dict(v); v["id"] = i
                out.append(v)
                if len(out) >= limit:
                    break
        return out

    def get_submission(self, i):
        v = self.get(f"sub:{i}")
        if v is not None:
            v = dict(v); v["id"] = i
        return v

    def update_submission(self, i, status, reply):
        v = self.get(f"sub:{i}")
        if v is None:
            return False
        v["status"] = status; v["reply"] = reply
        self.put(f"sub:{i}", v)
        return True

    def delete_submission(self, i):
        v = self.get(f"sub:{i}")
        if v and v.get("tracking_hash"):
            self.remove(f"track:{v['tracking_hash']}")
        self.remove(f"sub:{i}")

    def submission_stats(self):
        """Per-queue totals + new (received) counts and the latest submissions.

        One prefix listing of sub: keys (the same query list_submissions
        already makes), aggregated in memory: no content filters, so no
        full-table scan of the shared store.
        """
        stats = {k: {"total": 0, "new": 0} for k in KINDS}
        latest = []
        for i, v in self.list_suffix("sub:"):
            k = v.get("kind")
            if k in stats:
                stats[k]["total"] += 1
                if v.get("status") == "received":
                    stats[k]["new"] += 1
            vv = dict(v); vv["id"] = i
            latest.append(vv)
        latest.sort(key=lambda x: x["id"], reverse=True)
        return stats, latest[:5]

    # -- announcements
    def insert_announcement(self, title, body):
        i = new_id()
        self.put(f"ann:{i}", {"title": title, "body": body, "published": 0, "updated_at": ts()})
        return i

    def get_announcement(self, i):
        v = self.get(f"ann:{i}")
        if v is not None:
            v = dict(v); v["id"] = i
        return v

    def list_announcements(self, limit=200):
        out = []
        for i, v in self.list_suffix("ann:", limit):
            v = dict(v); v["id"] = i
            out.append(v)
        return out

    def update_announcement(self, i, **kw):
        v = self.get(f"ann:{i}")
        if v is None:
            return False
        v.update(kw); v["updated_at"] = ts()
        self.put(f"ann:{i}", v)
        return True

    def announcement_stats(self):
        rows = self.list_announcements(200)
        return {"total": len(rows), "published": sum(1 for v in rows if v.get("published"))}

    def published_notices(self, limit=15):
        rows = [v for v in self.list_announcements(200) if v.get("published")]
        rows.sort(key=lambda v: (v.get("updated_at", 0), v["id"]), reverse=True)
        return rows[:limit]

    # -- content blocks
    def get_content(self, field):
        v = self.get(f"content:{field}")
        return v.get("body", "") if v else ""

    def all_content(self):
        return {f: self.get_content(f) for f in CONTENT}

    def set_content(self, field, body):
        self.put(f"content:{field}", {"body": body})

    # -- sessions
    def create_session(self, token_hash, expires_at):
        self.put(f"session:{token_hash}", {"expires_at": expires_at})

    def session_valid(self, token_hash):
        v = self.get(f"session:{token_hash}")
        return bool(v and v.get("expires_at", 0) > ts())

    def delete_session(self, token_hash):
        self.remove(f"session:{token_hash}")

    def purge_sessions(self):
        rows = self._call("GET", "?key=like." + self._q(self.prefix+"session:*") +
                          "&select=key,value&limit=500") or []
        for r in rows:
            if r["value"].get("expires_at", 0) <= ts():
                self._call("DELETE", "?key=eq." + self._q(r["key"]), prefer="return=minimal")

    # -- rate limiting
    def rate_increment(self, bucket, window):
        suffix = f"rate:{bucket}:{window}"
        v = self.get(suffix)
        n = int(v.get("n", 0)) + 1 if v else 1
        self.put(suffix, {"n": n})
        return n

    def ping(self):
        self._call("GET", "?key=eq." + self._q(self.prefix+"__ping__") + "&select=key")
        return True

def store():
    return Store()

class UserError(Exception):
    def __init__(self, msg, status=400):
        self.msg = msg
        self.status = status

class Request:
    def __init__(self, env):
        self.env = env
        self.method = env.get("REQUEST_METHOD", "GET")
        self.path = env.get("PATH_INFO", "/")
        self.secret = os.environ.get("JAMIA_SECRET", "")
        self.origin = os.environ.get("JAMIA_PUBLIC_ORIGIN", "").rstrip("/")
        self.site_origin = os.environ.get("JAMIA_SITE_ORIGIN", "").rstrip("/")
        self.secure = self.origin.startswith("https://")
        self.cookies = SimpleCookie()
        try:
            self.cookies.load(env.get("HTTP_COOKIE", ""))
        except Exception:
            self.cookies = SimpleCookie()
        self.set = []
        self.sid = self.cookie("jamia_session")
        self.nonce = self.cookie("jamia_nonce")
        if not re.fullmatch(r"[\w-]{40,60}", self.nonce):
            self.nonce = secrets.token_urlsafe(32)
            self.set_cookie("jamia_nonce", self.nonce, 7200)

    def cookie(self, name):
        return self.cookies[name].value if name in self.cookies else ""

    def set_cookie(self, name, val, age):
        self.set.append(("Set-Cookie", f"{name}={val}; Path=/; HttpOnly; SameSite=Strict; Max-Age={age}" +
            ("; Secure" if self.secure else "")))

    def csrf(self):
        return hmac.new(self.secret.encode(), (self.nonce+"|"+self.sid).encode(), "sha256").hexdigest()

    def _parse_form(self):
        if self.env.get("CONTENT_TYPE", "").split(";")[0] != "application/x-www-form-urlencoded":
            raise UserError("فارم کا انداز درست نہیں۔", 415)
        try:
            n = int(self.env.get("CONTENT_LENGTH", "") or "0")
            if not 0 < n <= 42000:
                raise UserError("فارم کا حجم قابل قبول نہیں۔", 413)
            d = parse_qs(self.env["wsgi.input"].read(n).decode(), max_num_fields=22, keep_blank_values=True)
        except (ValueError, UnicodeError) as e:
            raise UserError("فارم پڑھا نہیں جا سکا۔") from e
        if any(len(v) != 1 for v in d.values()):
            raise UserError("براہِ کرم فارم دوبارہ کھولیں۔")
        return {k: v[0] for k, v in d.items()}

    def data(self):
        f = self._parse_form()
        origin = self.env.get("HTTP_ORIGIN")
        if self.origin and origin and origin != self.origin:
            raise UserError("یہ درخواست قبول نہیں کی گئی۔", 403)
        if not hmac.compare_digest(f.get("_csrf", "").encode(), self.csrf().encode()):
            raise UserError("فارم کی مدت ختم ہو گئی۔ صفحہ دوبارہ کھولیں۔", 403)
        return f

    def data_api(self):
        # Cross-origin submissions from the static public site: the exact
        # Origin check in api_submit() is the CSRF defence (browsers always
        # send Origin on POST), so no cookie token is required here.
        return self._parse_form()

def text_field(f, name, size, required=True, strip=True):
    s = f.get(name, "")
    if strip: s = s.strip()
    if len(s) > size or (required and not s) or "\x00" in s:
        raise UserError("براہِ کرم تمام ضروری خانے درست اور مقررہ حد میں بھریں۔")
    return s

def form_field(name, label, kind="text", length=100, required=True, value=""):
    attrs = (" required" if required else "")
    n = esc(name); v = esc(value)
    if kind == "textarea":
        ctrl = f'<textarea name="{n}" id="{n}" maxlength="{length}"{attrs}>{v}</textarea>'
    elif isinstance(kind, list):
        ctrl = f'<select name="{n}" id="{n}"{attrs}>'+"".join(f'<option>{esc(opt)}</option>' for opt in kind)+"</select>"
    else:
        autocomplete = ' autocomplete="current-password"' if kind == "password" else ""
        ctrl = f'<input type="{esc(kind)}" name="{n}" id="{n}" value="{v}" maxlength="{length}"{attrs}{autocomplete}>'
    return f'<div class="form-field"><label for="{n}">{esc(label)}</label>{ctrl}</div>'

def form(req, action, body, caption, extra=""):
    return (f'<form action="{esc(action)}" method="post" {extra}>'
            f'<input type="hidden" name="_csrf" value="{req.csrf()}">{body}'
            f'<button class="btn green" type="submit">{esc(caption)}</button></form>')

def shell(title, content, nav=""):
    return f"""<!doctype html><html lang="ur" dir="rtl"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)} | جامعہ غوثیہ رضویہ</title>
<link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/typography.css">
<link rel="stylesheet" href="/site.css"></head><body>
<header class="portal-head"><a href="/">جامعہ غوثیہ رضویہ · سرورق</a><h1>{esc(title)}</h1></header>
<main class="portal">{nav}{content}</main></body></html>"""

def notice_cards(db):
    rows = db.published_notices(15)
    if not rows:
        return ""
    entries = "".join(f'<article><h4>{esc(x["title"])}</h4><p>{esc(x["body"])}</p></article>' for x in rows)
    return f'<section class="notice-stack"><div class="wrap"><h3>تازہ اعلانات</h3>{entries}</div></section>'

def rate(req, db, scope, limit, seconds):
    ip = req.env.get("REMOTE_ADDR", "local")
    # Prefer the last address added by the single trusted edge, not the first supplied by the client.
    if os.environ.get("JAMIA_TRUST_EDGE") == "1":
        ip = req.env.get("HTTP_X_FORWARDED_FOR", ip).split(",")[-1].strip()[:80] or ip
    b = hmac.new(req.secret.encode(), (scope+"|"+ip).encode(), "sha256").hexdigest()
    now = ts()
    window = now - now % seconds
    n = db.rate_increment(b, window)
    if n > limit:
        raise UserError("ابھی بہت سی کوششیں ہوئی ہیں۔ کچھ دیر بعد دوبارہ کوشش کریں۔",429)

def authenticated(req, db):
    return bool(re.fullmatch(r"[\w-]{40,60}", req.sid) and db.session_valid(digest(req.sid)))

def redirect(path):
    return 303, "", [("Location",path)]

def pub_page(req, db):
    page = (ROOT/PAGES[req.path]).read_text()
    slot=next((k for k,v in TARGETS.items() if req.path==v),None)
    if req.path in ("/","/index.html"):
        slot="home"
        page = page.replace("<!--NOTICES-->", notice_cards(db))
    if slot is not None:
        note=db.get_content(slot)
        page=page.replace("<!--ADMINCONTENT-->", f'<div class="wrap"><p class="status-box preserve">{esc(note)}</p></div>' if note else "")
    for kind, path in TARGETS.items():
        if req.path == path:
            body = "".join(form_field(*x) for x in FIELDS[kind])
            body += '<div class="sr-trap" aria-hidden="true"><label for="website">Website</label><input id="website" name="website" tabindex="-1" autocomplete="off"></div>'
            body += '<p>معلومات صرف متعلقہ درخواست کے لیے استعمال ہوں گی۔ <a href="/privacy">رازداری</a>۔ درخواست بھیجنے کے بعد اپنا پیروی کوڈ محفوظ رکھیں۔</p>'
            page = page.replace("<!--FORM-->", form(req, "/submit/"+kind, body, "جمع کریں"))
    return page

def validate_submission(db, kind, f):
    if f.get("website",""):
        raise UserError("درخواست جمع نہیں ہوئی۔")
    data = {}
    for name, _, options, size, required in FIELDS[kind]:
        val = text_field(f,name,size,required)
        if isinstance(options,list) and val and val not in options:
            raise UserError("درج شدہ شعبہ منتخب کریں۔")
        data[name] = val
    if kind=="admissions":
        normalized="".join(x for x in data["contact"] if x.isdecimal())
        if not 7 <= len(normalized) <= 16:
            raise UserError("رابطے کا درست نمبر لکھیں۔")
    track = secrets.token_urlsafe(24)
    db.insert_submission(kind, data, digest(track))
    return track

def send_request(req, db, kind, f):
    rate(req,db,"request",15,3600)
    track = validate_submission(db, kind, f)
    return shell("درخواست وصول ہو گئی", f'<section class="portal-card"><p>اس کوڈ کو محفوظ رکھیں۔ جواب اور درخواست کی حالت دیکھنے کے لیے یہ درکار ہوگا۔ کوڈ کسی غیر متعلقہ شخص کو نہ دیں۔</p><p><bdi class="code">{esc(track)}</bdi></p><a href="/track">درخواست کی حالت دیکھیں</a></section>')

def track_page(req, db, f=None):
    result = ""
    if f is not None:
        rate(req,db,"track",40,3600)
        code = text_field(f,"code",60)
        row = db.submission_by_hash(digest(code))
        result = (f'<div class="status-box"><p>نوعیت: {KINDS[row["kind"]]}</p><p>حالت: {STATUSES[row["status"]]}</p>'
                  + (f'<p class="preserve">{esc(row["reply"])}</p>' if row["reply"] else "")+"</div>") if row else "<p>اس کوڈ سے کوئی درخواست نہیں ملی۔</p>"
    return shell("درخواست کی حالت", f'<section class="portal-card">{form(req,"/track",form_field("code","پیروی کوڈ","text",60),"حالت دیکھیں")}{result}</section>')

def login(req, db, f):
    rate(req,db,"login",8,900)
    u=text_field(f,"username",120)
    p=text_field(f,"password",220,strip=False)
    user=os.environ.get("JAMIA_ADMIN_USER","admin")
    pw=os.environ.get("JAMIA_ADMIN_PASSWORD","")
    valid_user=hmac.compare_digest(digest(u),digest(user))
    valid_pw=hmac.compare_digest(digest(p),digest(pw))
    if not (valid_user and valid_pw and len(pw)>=16):
        raise UserError("یوزرنیم یا پاس ورڈ درست نہیں۔",401)
    db.purge_sessions()
    token=secrets.token_urlsafe(32)
    db.create_session(digest(token),ts()+8*3600)
    req.set_cookie("jamia_session",token,8*3600)
    return redirect("/admin")

def admin_nav(req):
    links="".join(f'<a href="/admin/{k}">{v}</a>' for k,v in KINDS.items())
    return f'<nav class="portal-menu"><a href="/admin">ڈیش بورڈ</a><a href="/admin/announcements">اعلانات</a><a href="/admin/content">سائٹ کا مواد</a>{links}{form(req,"/admin/logout","","لاگ آؤٹ")}</nav>'

def fmt_date(epoch):
    return time.strftime("%Y-%m-%d", time.gmtime(epoch or 0))

def admin_dashboard(req, db):
    stats, latest = db.submission_stats()
    ann = db.announcement_stats()
    cards = []
    for k, label in KINDS.items():
        s = stats[k]
        cards.append(f'<a class="dash-card" href="/admin/{k}"><span class="dash-label">{esc(label)}</span>'
                     f'<b class="dash-num">{s["total"]}</b>'
                     f'<span class="dash-sub">نئی درخواستیں: {s["new"]}</span></a>')
    cards.append(f'<a class="dash-card" href="/admin/announcements"><span class="dash-label">اعلانات</span>'
                 f'<b class="dash-num">{ann["published"]}</b>'
                 f'<span class="dash-sub">شائع شدہ · کل اعلانات: {ann["total"]}</span></a>')
    items = []
    for x in latest:
        p = x.get("payload", {})
        who = p.get("name") or p.get("title") or "بے نام"
        title = p.get("title", "")
        extra = f' · {esc(title)}' if title and title != who else ""
        items.append(f'<li><a href="/admin/{x["kind"]}#request-{x["id"]}">'
                     f'<b>{esc(KINDS.get(x["kind"], x["kind"]))}</b> · {esc(who)}{extra}</a>'
                     f'<span class="dash-meta">{fmt_date(x.get("created_at", 0))} · {esc(STATUSES.get(x["status"], x["status"]))}</span></li>')
    latest_html = ('<ul class="dash-latest">' + "".join(items) + "</ul>") if items else "<p>ابھی کوئی درخواست موصول نہیں ہوئی۔</p>"
    shortcuts = ('<div class="dash-shortcuts">'
                 '<a class="dash-link" href="/admin/announcements">اعلانات</a>'
                 '<a class="dash-link" href="/admin/content">سائٹ کا مواد</a>'
                 + "".join(f'<a class="dash-link" href="/admin/{k}">{esc(v)}</a>' for k, v in KINDS.items())
                 + '<a class="dash-link" href="/">عوامی سائٹ</a></div>')
    content = ('<section class="dash-grid">' + "".join(cards) + "</section>"
               f'<section class="portal-card"><h2>تازہ ترین درخواستیں</h2>{latest_html}</section>'
               f'<section class="portal-card"><h2>فوری روابط</h2>{shortcuts}</section>')
    return shell("انتظامی پینل", content, admin_nav(req))

def admin_announcements(req, db, edit=None):
    rows=db.list_announcements(200)
    row=None
    if edit is not None:
        row=db.get_announcement(edit)
        if not row:
            raise UserError("اعلان نہیں ملا۔", 404)
    fields=form_field("title","عنوان",length=120,value=row["title"] if row else "")+form_field(
        "body","اعلان کی عبارت","textarea",3000,value=row["body"] if row else "")
    modal=f'<section class="portal-card"><h2>{"اعلان میں ترمیم" if row else "نیا اعلان"}</h2>{form(req,"/admin/notice/"+str(edit or 0),fields,"مسودہ محفوظ کریں" if not row or not row["published"] else "تبدیلی محفوظ کریں")}</section>'
    cards=[]
    for item in rows:
        i=item["id"]
        publish=form(req,f"/admin/notice/{i}/visibility",'<input type="hidden" name="published" value="'+("0" if item["published"] else "1")+'">',"سرورق سے ہٹائیں" if item["published"] else "شائع کریں")
        delete=form(req,f"/admin/notice/{i}/delete","","اعلان حذف کریں")
        cards.append(f'<article class="portal-card"><h3>{esc(item["title"])}</h3><p>{"شائع شدہ" if item["published"] else "مسودہ"}</p><p class="preserve">{esc(item["body"])}</p><div class="portal-actions"><a href="/admin/notice/{i}">ترمیم کریں</a>{publish}{delete}</div></article>')
    return shell("اعلانات",modal+'<h2>اعلانات کی فہرست</h2>'+("".join(cards) or "<p>ابھی کوئی اعلان نہیں۔</p>"),admin_nav(req))

def admin_queue(req,db,kind):
    q=parse_qs(req.env.get("QUERY_STRING",""),max_num_fields=10)
    try: before=max(1,min(int(q.get("before",["9223372036854775807"])[0]),2**63-1))
    except ValueError: before=2**63-1
    rows=db.list_submissions(kind,before,31)
    cards=[]
    for x in rows[:30]:
        i=x["id"]
        fields={name:label for name,label,*_ in FIELDS[kind]}
        payload=x["payload"]
        details="".join(f'<dt>{esc(fields.get(k,k))}</dt><dd class="preserve">{esc(v)}</dd>' for k,v in payload.items() if v)
        options="".join(f'<option value="{k}"{" selected" if k==x["status"] else ""}>{label}</option>' for k,label in STATUSES.items())
        body=f'<label for="status-{i}">حالت</label><select name="status" id="status-{i}">{options}</select><label for="reply-{i}">درخواست گزار کے لیے جواب (پیروی کوڈ پر دکھے گا)</label><textarea id="reply-{i}" name="reply" maxlength="3500">{esc(x["reply"])}</textarea>'
        delete=form(req,f"/admin/request/{i}/delete","","درخواست حذف کریں")
        cards.append(f'<article class="request-card" id="request-{i}"><h2>درخواست <bdi>#{i}</bdi></h2><dl>{details}</dl>{form(req,f"/admin/request/{i}",body,"حالت اور جواب محفوظ کریں")}{delete}</article>')
    next_page=f'<a href="/admin/{kind}?before={rows[29]["id"]}">مزید درخواستیں</a>' if len(rows)>30 else ""
    return shell(KINDS[kind],("".join(cards) or "<p>ابھی کوئی درخواست نہیں۔</p>")+next_page,admin_nav(req))

# ------------------------------------------------------------------- API
def api_headers(req):
    h=[("Content-Type","application/json")]
    if req.site_origin and req.env.get("HTTP_ORIGIN")==req.site_origin:
        h.append(("Access-Control-Allow-Origin",req.site_origin))
        h.append(("Vary","Origin"))
    return h

def api_submit(req, db, kind):
    try:
        if not req.site_origin or req.env.get("HTTP_ORIGIN") != req.site_origin:
            raise UserError("یہ درخواست قبول نہیں کی گئی۔", 403)
        f = req.data_api()
        rate(req,db,"request",15,3600)
        track = validate_submission(db, kind, f)
    except UserError as e:
        return e.status, json.dumps({"ok": False, "error": e.msg}, ensure_ascii=False), api_headers(req)
    return 201, json.dumps({"ok": True, "code": track}, ensure_ascii=False), api_headers(req)

def api_notices(req, db):
    data = {"announcements": [{"title": x["title"], "body": x["body"], "updated_at": x["updated_at"]}
                              for x in db.published_notices(15)],
            "content": db.all_content()}
    return 200, json.dumps(data, ensure_ascii=False), api_headers(req)

def route(req, db):
    method,p=req.method,req.path
    if method=="GET" and p=="/api/notices": return api_notices(req,db)
    if method=="POST" and p.startswith("/api/submit/") and p.removeprefix("/api/submit/") in KINDS:
        return api_submit(req,db,p.removeprefix("/api/submit/"))
    if method=="GET":
        if p in PAGES: return 200,pub_page(req,db),[]
        if p=="/track": return 200,track_page(req,db),[]
        if p=="/privacy":
            return 200,shell("رازداری",'<section class="portal-card"><p>داخلہ فارم پر طالب علم کا نام، سرپرست کا نمبر اور منتخب شعبہ محفوظ ہوتے ہیں۔ دارالافتاء کا سوال نام اور فون نمبر کے بغیر جمع کیا جا سکتا ہے۔ رابطے کے پیغام کے لیے بھی فون نمبر لازم نہیں۔</p><p>درخواست کی تفصیل صرف مجاز منتظم دیکھ سکتا ہے۔ درخواست کی حالت اور جواب دیکھنے کے لیے نجی پیروی کوڈ دیا جاتا ہے۔ اس کوڈ کو آگے شیئر نہ کریں۔ سوال میں شناختی نمبر، مکمل پتا، یا دوسری غیر ضروری ذاتی معلومات درج نہ کریں۔</p><p>اپنی معلومات کی اصلاح یا حذف کرنے کے لیے <a href="/contact.html">جامعہ سے رابطہ کریں</a>۔</p></section>'),[]
        if p=="/admin/login":
            if authenticated(req,db): return redirect("/admin")
            fields=form_field("username","یوزرنیم",length=120)+form_field("password","پاس ورڈ","password",220)
            return 200,shell("انتظامی لاگ اِن",f'<section class="portal-card">{form(req,"/admin/login",fields,"لاگ اِن")}</section>'),[]
        if p=="/admin" or p.startswith("/admin/"):
            if not authenticated(req,db): return redirect("/admin/login")
            if p=="/admin": return 200,admin_dashboard(req,db),[]
            if p=="/admin/announcements": return 200,admin_announcements(req,db),[]
            if p=="/admin/content":
                values=db.all_content()
                fields="".join(form_field(k,v,"textarea",1500,False,values.get(k,"")) for k,v in CONTENT.items())
                return 200,shell("سائٹ کا مواد",form(req,"/admin/content",fields,"مواد محفوظ کریں"),admin_nav(req)),[]
            if p.removeprefix("/admin/") in KINDS: return 200,admin_queue(req,db,p.removeprefix("/admin/")),[]
            if m:=re.fullmatch(r"/admin/notice/([1-9]\d{0,18})",p):
                return 200,admin_announcements(req,db,int(m[1])),[]
    if method=="POST":
        if p.startswith("/admin/") and p!="/admin/login" and not authenticated(req,db):
            raise UserError("پہلے لاگ اِن کریں۔",403)
        f=req.data()
        if p=="/admin/login": return login(req,db,f)
        if p=="/admin/logout":
            db.delete_session(digest(req.sid))
            req.set_cookie("jamia_session","",0)
            return redirect("/admin/login")
        if p=="/track": return 200,track_page(req,db,f),[]
        if p=="/admin/content":
            for k in CONTENT:
                db.set_content(k, text_field(f,k,1500,False))
            return redirect("/admin/content")
        if p.startswith("/submit/") and p.removeprefix("/submit/") in KINDS:
            return 201,send_request(req,db,p.removeprefix("/submit/"),f),[]
        if m:=re.fullmatch(r"/admin/notice/(\d{1,18})(/visibility|/delete)?",p):
            i=int(m[1])
            if m[2]=="/delete":
                if not i or not db.get_announcement(i): raise UserError("اعلان نہیں ملا۔",404)
                db.remove(f"ann:{i}")
                return redirect("/admin/announcements")
            if m[2]=="/visibility":
                if f.get("published") not in ("0","1") or not i: raise UserError("تبدیلی قبول نہیں ہوئی۔")
                ok=db.update_announcement(i,published=int(f["published"]))
            else:
                title=text_field(f,"title",120)
                body=text_field(f,"body",3000)
                if not i:
                    db.insert_announcement(title,body)
                    return redirect("/admin/announcements")
                ok=db.update_announcement(i,title=title,body=body)
            if not ok: raise UserError("اعلان نہیں ملا۔",404)
            return redirect("/admin/announcements")
        if m:=re.fullmatch(r"/admin/request/([1-9]\d{0,18})(/delete)?",p):
            i=int(m[1])
            row=db.get_submission(i)
            if not row: raise UserError("درخواست نہیں ملی۔",404)
            if m[2]=="/delete":
                db.delete_submission(i)
                return redirect("/admin/"+row["kind"])
            st=f.get("status","")
            if st not in STATUSES: raise UserError("درست حالت منتخب کریں۔")
            reply=text_field(f,"reply",3500,False)
            db.update_submission(i,st,reply)
            return redirect("/admin/"+row["kind"]+"#request-"+str(i))
    raise UserError("درخواست کردہ صفحہ نہیں ملا۔",404)

def application(env, start_response):
    req=Request(env)
    ctype="text/html; charset=utf-8"
    headers=[]
    maxage="no-store"
    try:
        if req.path=="/healthz" and req.method in ("GET","HEAD"):
            store().ping()
            status,data,ctype=200,b"ok","text/plain"
        elif req.method in ("GET","HEAD") and ASSET.fullmatch(req.path) and (p:=ROOT/req.path[1:]).is_file():
            status,data,ctype=200,p.read_bytes(),mimetypes.guess_type(p)[0] or "application/octet-stream"
            maxage="public, max-age=3600"
        elif len(req.secret)<32 or (os.environ.get("JAMIA_PRODUCTION")=="1" and not req.secure) or (req.origin and not req.secure and not req.origin.startswith("http://127.0.0.1:")):
            raise UserError("سائٹ کی ترتیب ابھی مکمل نہیں ہے۔",503)
        elif req.method not in ("GET","POST","HEAD"):
            raise UserError("درخواست قبول نہیں ہوئی۔",405)
        else:
            if req.method=="HEAD": req.method="GET"
            status,data,headers=route(req,store())
    except UserError as e:
        status,data=e.status,shell("اطلاع",f'<div class="portal-card"><p>{esc(e.msg)}</p><a href="/">سرورق</a></div>')
    except Exception:
        import traceback
        traceback.print_exc(file=env.get("wsgi.errors"))
        status,data=500,shell("عارضی خرابی","<p>براہِ کرم کچھ دیر بعد دوبارہ کوشش کریں۔</p>")
    if isinstance(data,str): data=data.encode()
    route_ct=next((v for k,v in headers if k.lower()=="content-type"), None)
    extra=[h for h in headers if h[0].lower()!="content-type"]
    start_response(f"{status} {HTTPStatus(status).phrase}",extra+[
        ("Content-Type",route_ct or ctype),("Content-Length",str(len(data))),("Cache-Control",maxage),
        ("X-Content-Type-Options","nosniff"),("X-Frame-Options","DENY"),("Referrer-Policy","no-referrer"),
        ("Permissions-Policy","camera=(), microphone=(), geolocation=()"),
        ("Content-Security-Policy","default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src 'self' https://fonts.gstatic.com; img-src 'self' data:; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")
    ]+(req.set if maxage=="no-store" else [])+([("Strict-Transport-Security","max-age=31536000")] if req.secure else []))
    return [b"" if env.get("REQUEST_METHOD")=="HEAD" else data]

if __name__=="__main__":
    from wsgiref.simple_server import make_server
    port=int(os.environ.get("PORT","8080"))
    with make_server("127.0.0.1",port,application) as srv:
        print(f"Local development: http://127.0.0.1:{port}/",flush=True)
        srv.serve_forever()
