'use strict';
const el=document.getElementById('hijri');
if(el)try{el.textContent=new Intl.DateTimeFormat('ur-PK-u-ca-islamic',{dateStyle:'long',timeZone:'Asia/Karachi'}).format(new Date());}catch{el.hidden=true;}
