'use strict';
const nav=document.querySelector('.nav .links');
if(nav){
 nav.id='jamia-navigation';nav.setAttribute('role','navigation');nav.setAttribute('aria-label','مرکزی مینیو');
 const active=nav.querySelector('.on');if(active)active.setAttribute('aria-current','page');
 const toggle=document.createElement('button');toggle.type='button';toggle.className='menu-toggle';toggle.textContent='مینیو';toggle.setAttribute('aria-controls',nav.id);toggle.setAttribute('aria-expanded','false');nav.before(toggle);
 const set=open=>{nav.classList.toggle('is-open',open);toggle.setAttribute('aria-expanded',String(open));toggle.textContent=open?'بند کریں':'مینیو';};
 toggle.addEventListener('click',()=>set(toggle.getAttribute('aria-expanded')!=='true'));
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&toggle.getAttribute('aria-expanded')==='true'){set(false);toggle.focus();}});
 nav.addEventListener('click',e=>{if(e.target.closest('a'))set(false);});
}
