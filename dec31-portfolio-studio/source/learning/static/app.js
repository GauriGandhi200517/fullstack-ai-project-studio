'use strict';
const slug=document.body.dataset.slug,base=document.body.dataset.base;
const color=document.body.dataset.accent;
document.documentElement.style.setProperty('--accent',color);
for(const c of document.querySelectorAll('.card'))c.style.setProperty('--accent',c.dataset.color);
const theme=document.getElementById('theme');
function toggleTheme(dark){document.documentElement.classList.toggle('dark',dark);theme.textContent=dark?'Light mode':'Dark mode';try{localStorage.setItem('studylab-theme',dark?'dark':'light')}catch(_){}}
let saved;try{saved=localStorage.getItem('studylab-theme')}catch(_){} if(saved==='dark')toggleTheme(true);
theme.addEventListener('click',()=>toggleTheme(!document.documentElement.classList.contains('dark')));
const form=document.getElementById('analysis');
if(form){
  const by=id=>document.getElementById(id);
  const el=(tag,value)=>{const x=document.createElement(tag);if(value!==undefined)x.textContent=String(value);return x};
  let current=null;
  function show(r){
    current=r;
    by('metrics').replaceChildren(...Object.entries(r.metrics).map(([key,val])=>{const item=el('div');item.className='metric';item.append(el('b',val),el('span',key));return item}));
    const bars=r.chart||[];const max=Math.max(1,...bars.map(b=>Math.abs(Number(b[1]))||0));
    by('bars').replaceChildren(...bars.slice(0,30).map(([label,v])=>{const row=el('div');row.className='bar';const track=el('div');track.className='track';const fill=el('div');fill.className='fill';fill.style.width=(Math.min(100,Math.abs(Number(v))/max*100)||0)+'%';track.append(fill);row.append(el('span',label),track,el('strong',v));return row}));
    const head=el('tr');for(const c of r.columns)head.append(el('th',c));by('table').querySelector('thead').replaceChildren(head);
    by('table').querySelector('tbody').replaceChildren(...r.rows.map(vals=>{const row=el('tr');for(const x of vals)row.append(el('td',x));return row}));
    by('notes').replaceChildren(...r.notes.map(n=>el('li',n)));
    by('status').textContent='Computed '+r.rows.length+' result rows. Values are illustrative for your synthetic input.';
    by('export').disabled=false;
  }
  let busy=false;
  async function run(e){if(e)e.preventDefault();if(busy)return;busy=true;const action=form.querySelector('button[type=submit]');action.disabled=true;by('sample').disabled=true;by('error').textContent='';by('export').disabled=true;current=null;
    const data={};for(const n of form.querySelectorAll('[name]'))data[n.name]=n.dataset.kind==='number'?Number(n.value):n.value;
    try{const resp=await fetch(base+'/api/'+slug,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const r=await resp.json();if(!resp.ok)throw Error(r.error||'Request failed');show(r)}
    catch(err){by('error').textContent=String(err.message||err);by('status').textContent='Analysis failed. Previous result shown for comparison only.'}
    finally{action.disabled=false;by('sample').disabled=false;busy=false}
  }
  form.addEventListener('submit',run);
  by('sample').addEventListener('click',async()=>{if(busy)return;by('sample').disabled=true;try{const r=await fetch(base+'/sample/'+slug);if(!r.ok)throw Error('Sample unavailable');const p=await r.json();for(const n of form.querySelectorAll('[name]'))n.value=p[n.name];await run()}catch(err){by('error').textContent=String(err.message||err)}finally{by('sample').disabled=false}});
  by('export').addEventListener('click',()=>{if(!current)return;const u=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}));const a=el('a');a.href=u;a.download=slug+'-result.json';a.click();setTimeout(()=>URL.revokeObjectURL(u),0)});
}
