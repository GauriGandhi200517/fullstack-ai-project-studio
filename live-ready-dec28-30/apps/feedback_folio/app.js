"use strict";
const text=document.querySelector('#text'), status=document.querySelector('#status'), results=document.querySelector('#results'), run=document.querySelector('#run'), download=document.querySelector('#download');
let current=null;
const node=(tag,content,cls)=>{const el=document.createElement(tag);if(content!==undefined)el.textContent=String(content);if(cls)el.className=cls;return el;};
async function loadSample(){try{const req=await fetch('./sample.json',{cache:'no-store'});if(!req.ok)throw Error('Sample unavailable');text.value=(await req.json()).text;status.textContent='Synthetic example ready. Run analysis.';}catch(err){status.textContent=err.message;}}
function render(data){
 results.replaceChildren();
 const metrics=node('div',undefined,'metrics');
 for(const metric of data.metrics){const block=node('div',undefined,'metric');block.append(node('span',metric.label),node('strong',metric.value));metrics.append(block);}
 results.append(metrics);
 const wrap=node('div',undefined,'table-wrap');const table=node('table'); const head=node('thead');const hrow=node('tr');
 for(const header of data.headers)hrow.append(node('th',header));head.append(hrow);table.append(head);
 const body=node('tbody');for(const row of data.rows){const tr=node('tr');for(const cell of row)tr.append(node('td',cell));body.append(tr);}table.append(body);wrap.append(table);results.append(wrap);
 const notes=node('div',undefined,'notes');notes.append(node('h3','Interpretation notes'));for(const note of data.notes)notes.append(node('p',note));results.append(notes);
}
document.querySelector('#sample').addEventListener('click',loadSample);
document.querySelector('#clear').addEventListener('click',()=>{text.value='';current=null;results.replaceChildren(node('p','Ready when you are.','empty'));download.disabled=true;status.textContent='Cleared.';});
document.querySelector('#theme').addEventListener('click',()=>{const root=document.documentElement;const active=root.dataset.theme==='dark';root.dataset.theme=active?'light':'dark';document.querySelector('#theme').textContent=active?'Dark theme':'Light theme';});
run.addEventListener('click',async()=>{run.disabled=true;status.textContent='Analyzing on the demo backend…';try{const req=await fetch('./api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({text:text.value})});const data=await req.json();if(!req.ok)throw Error(data.error||'Analysis failed');current=data;render(data);download.disabled=false;status.textContent=`Analyzed ${data.rows.length} rows successfully.`;}catch(err){current=null;download.disabled=true;results.replaceChildren(node('p','No result for the current input.','empty'));status.textContent=err.message;}finally{run.disabled=false;}});
download.addEventListener('click',()=>{if(!current)return;const url=URL.createObjectURL(new Blob([JSON.stringify(current,null,2)],{type:'application/json'}));const a=node('a');a.href=url;a.download='analysis.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),500);});
loadSample();
