# جامعہ غوثیہ رضویہ · پورٹل بیک اینڈ

Backend service for the Jamia Ghosia Rizvia website, adapted from the
functional website package prepared in ChatGPT ("Love"). The public website
stays the static site in this repo's root
(https://jamia-ghousia-rizvia-lahore.onrender.com). This service provides:

- `POST /api/submit/<admissions|ifta|contact>` — form submissions from the
  static site (exact-Origin check, honeypot, rate limit), returns the
  applicant's private tracking code as JSON.
- `GET /api/notices` — published announcements + office content blocks for
  the static site's homepage and form pages.
- `/track` — applicants check status and the office reply with their code.
- `/admin` — password-protected office panel: announcements (draft/publish),
  site content blocks, and the three request queues (status + reply + delete).

Storage is the user's existing Supabase project (table `wa_panel_store`,
keys prefixed `jamia:`), the same pattern as the WhatsApp panel, so records
survive restarts and redeploys on the free plan. No local disk is used.

## Run locally

```sh
pip install -r requirements.txt
JAMIA_SECRET=<32+ chars> JAMIA_ADMIN_PASSWORD=<16+ chars> \
SUPABASE_URL=https://lebrmiqbncjzasesrzgw.supabase.co \
SUPABASE_SERVICE_KEY=<service role key> \
python app.py   # http://127.0.0.1:8080
```

## Deploy on Render (one-time, dashboard)

Create a Web Service from this repo with Root Directory `server`
(or use this folder's `render.yaml` as a Blueprint), Docker runtime, free
plan, and set the env vars listed in `render.yaml`. `JAMIA_ADMIN_PASSWORD`
and `SUPABASE_SERVICE_KEY` are entered in the dashboard only; they are never
committed. Expected URL: https://jamia-ghousia-rizvia-portal.onrender.com
(the static site's `script.js` points at this URL as `JAMIA_API`).
