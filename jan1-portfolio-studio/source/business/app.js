'use strict';
const $=s=>document.querySelector(s);
const theme=$('#theme');
theme.addEventListener('click',()=>{const dark=document.body.dataset.theme!=='dark';document.body.dataset.theme=dark?'dark':'light';theme.textContent=dark?'Light theme':'Dark theme';});
const app=$('[data-app]');
if(app){
 const slug=app.dataset.app, scenario=$('#scenario'), run=$('#run'), reset=$('#sample'), status=$('#status'), download=$('#download'), summary=$('#summary'), head=$('#report thead'), body=$('#report tbody'), note=$('#note');
 let report=null,serial=0;
 function node(tag,text){const el=document.createElement(tag);if(text!==undefined)el.textContent=String(text);return el;}
 function clear(){report=null;download.disabled=true;summary.replaceChildren();head.replaceChildren();body.replaceChildren();note.textContent='';}
 function draw(data){
   clear();
   const dl=node('dl');dl.className='metrics';Object.entries(data.summary).forEach(([key,value])=>{const item=node('div');item.className='metric';item.append(node('dt',key),node('dd',value));dl.append(item);});summary.append(dl);
   const hr=node('tr');data.columns.forEach(x=>{const th=node('th',x);th.scope='col';hr.append(th);});head.append(hr);
   data.rows.forEach(values=>{const row=node('tr');values.forEach(v=>row.append(node('td',v)));body.append(row);});
   note.textContent=data.note;report=data;download.disabled=false;
 }
 async function analyze(){
   const current=++serial; clear();run.disabled=true;reset.disabled=true;status.textContent='Calculating…';
   try{JSON.parse(scenario.value);const res=await fetch('/business/api/'+slug,{method:'POST',headers:{'Content-Type':'application/json'},body:scenario.value});const data=await res.json();if(current!==serial)return;if(!res.ok)throw Error(data.error||'Request failed');draw(data);status.textContent='Report ready.';}
   catch(e){if(current===serial)status.textContent='Check the scenario: '+e.message;}
   finally{if(current===serial){run.disabled=false;reset.disabled=false;}}
 }
 async function load(){
   const current=++serial; clear();run.disabled=true;reset.disabled=true;status.textContent='Loading synthetic fixture…';
   try{const res=await fetch('/business/sample/'+slug);if(!res.ok)throw Error('Sample unavailable');const fixture=await res.json();if(current!==serial)return;scenario.value=JSON.stringify(fixture,null,2);await analyze();}
   catch(e){if(current===serial){status.textContent=e.message;run.disabled=false;reset.disabled=false;}}
 }
 run.addEventListener('click',analyze);reset.addEventListener('click',load);
 scenario.addEventListener('input',()=>{++serial;clear();run.disabled=false;reset.disabled=false;status.textContent='Scenario changed; analyze to refresh.';});
 download.addEventListener('click',()=>{if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=node('a');a.href=url;a.download=slug+'-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
 load();
}
