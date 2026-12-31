'use strict';
(()=>{
 const root=document.documentElement,slug=root.dataset.app,base=root.dataset.base||'';
 const $=id=>document.getElementById(id), el=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n};
 const theme=$('theme');let dark=false;
 try{dark=localStorage.getItem('design-workshop-theme')==='dark'}catch(e){}
 const setTheme=()=>{root.dataset.theme=dark?'dark':'light';theme.textContent=dark?'Light theme':'Dark theme';theme.setAttribute('aria-pressed',String(dark));try{localStorage.setItem('design-workshop-theme',root.dataset.theme)}catch(e){}};
 theme.addEventListener('click',()=>{dark=!dark;setTheme()});setTheme();if(!slug)return;
 const table=$('input'),thead=table.querySelector('thead'),tbody=table.querySelector('tbody'),error=$('error'),run=$('run'),exp=$('export');let catalog,report;
 const clear=()=>{report=null;exp.disabled=true;$('metrics').replaceChildren();$('visual').replaceChildren();$('result').replaceChildren();$('notes').replaceChildren();$('hint').hidden=false};
 const addRow=(record={})=>{if(tbody.children.length>=48){error.textContent='Maximum 48 rows.';return}const row=el('tr');for(const f of catalog.fields){const cell=el('td');let input;
 if(f.type==='select'){input=el('select');for(const x of f.options){const o=el('option',x);o.value=x;input.append(o)}}else{input=el('input');input.type=f.type==='number'?'number':'text';if(input.type==='number')input.step='any';else input.maxLength=500}
 input.setAttribute('aria-label',f.label);input.value=record[f.key]??(f.options?.[0]??'');input.addEventListener('input',clear);cell.append(input);row.append(cell)}
 const c=el('td'),rm=el('button','Remove');rm.type='button';rm.className='remove';rm.addEventListener('click',()=>{row.remove();clear()});c.append(rm);row.append(c);tbody.append(row)};
 const load=()=>{tbody.replaceChildren();for(const r of catalog.rows)addRow(r);error.textContent='';clear()};
 const read=()=>Array.from(tbody.children).map(row=>Object.fromEntries(catalog.fields.map((f,i)=>{const val=row.children[i].firstElementChild.value;if(f.type==='number'){if(val.trim()===''||!Number.isFinite(Number(val)))throw new Error(`${f.label}: enter a number.`);return[f.key,Number(val)]}return[f.key,val]})));
 function render(r){clear();report=r;exp.disabled=false;$('hint').hidden=true;for(const m of r.metrics){const item=el('div');item.className='metric';item.append(el('small',m.label),el('strong',m.value));$('metrics').append(item)}
 const chart=Array.isArray(r.chart)?r.chart:[];if(chart.length){const max=Math.max(1,...chart.map(v=>Number(v.value)||0));for(const item of chart){const row=el('div');row.className='bar';const track=el('div');track.className='track';const fill=el('div');fill.className='fill';fill.style.width=`${Math.max(0,Math.min(100,item.value/max*100))}%`;track.append(fill);row.append(el('span',item.label),track,el('span',item.value));$('visual').append(row)}}
 const head=el('thead'),hr=el('tr');for(const c of r.columns)hr.append(el('th',c));head.append(hr);const body=el('tbody');for(const vals of r.rows){const row=el('tr');for(const v of vals){const cell=el('td');if(slug==='colordelta'&&/^#[0-9a-f]{6}$/i.test(String(v))){const s=el('span');s.className='swatch';s.style.backgroundColor=v;cell.append(s)}cell.append(el('span',v));row.append(cell)}body.append(row)}$('result').append(head,body);
 if(slug==='gridrhythm'){for(const vals of r.rows){const card=el('div');card.append(el('strong',vals[0]));const grid=el('div');grid.className='grid-preview';for(let i=0;i<Math.min(48,vals[2]);i++)grid.append(el('span'));grid.setAttribute('aria-label',`${vals[2]} equal columns`);card.append(grid);$('visual').append(card)}}
 for(const n of r.notes)$('notes').append(el('li',n))}
 async function analyze(){clear();run.disabled=true;error.textContent='';try{const rows=read();const response=await fetch(`${base}/api/${slug}`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({rows})});const r=await response.json();if(!response.ok)throw new Error(r.error||'Analysis failed.');render(r)}catch(e){error.textContent=e.message||'Analysis failed.'}finally{run.disabled=false}}
 async function init(){try{const response=await fetch(`${base}/sample/${slug}`,{cache:'no-store'});if(!response.ok)throw new Error('Sample unavailable.');catalog=await response.json();const h=el('tr');for(const f of catalog.fields)h.append(el('th',f.label));h.append(el('th','Action'));thead.append(h);load();$('sample').addEventListener('click',load);$('add').addEventListener('click',()=>{addRow();clear()});run.addEventListener('click',analyze);exp.addEventListener('click',()=>{if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download=`${slug}-report.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),0)})}catch(e){error.textContent=e.message;run.disabled=true}}
 init();
})();
