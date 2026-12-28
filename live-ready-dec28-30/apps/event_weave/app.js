'use strict';
let spec, result=null;
const el=(id)=>document.getElementById(id);
const create=(tag,text)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=String(text);return x;};
function addRow(values=[]){
 const body=el('editor').tBodies[0]; if(body.rows.length>=100)return;
 const row=create('tr');
 spec.fields.forEach(([key,label,placeholder],i)=>{
  const td=create('td'),input=create('input');input.type='text';input.maxLength=120;input.placeholder=placeholder;input.setAttribute('aria-label',label+' row '+(body.rows.length+1));input.value=values[i]??'';input.dataset.field=key;td.append(input);row.append(td);
 });
 const td=create('td'),remove=create('button','×');remove.type='button';remove.className='remove';remove.setAttribute('aria-label','Remove row');remove.onclick=()=>{if(body.rows.length>1)row.remove();};td.append(remove);row.append(td);body.append(row);
}
function setting(key,label,value){
 const lab=create('label',label),i=create('input');i.id=key;i.value=value;i.type=key==='as_of'?'date':'text';i.maxLength=24;lab.append(i);el('settings').append(lab);
}
function loadSample(){
 el('editor').tBodies[0].replaceChildren();spec.sample.forEach(add=>addRow(add));
 if(spec.date)el('as_of').value='2026-12-28';
 if(spec.budget)el('budget').value='250.00';
 if(spec.capacity){el('tables').value='3';el('capacity').value='4';}
}
function title(key){return key.replaceAll('_',' ').replace(/^\w/,x=>x.toUpperCase());}
function table(target,rows){
 const root=el(target);root.replaceChildren();
 if(!rows.length){root.append(create('p','No entries in this view.'));return;}
 const t=create('table'),head=create('thead'),r=create('tr'),keys=Object.keys(rows[0]);
 keys.forEach(k=>r.append(create('th',title(k))));head.append(r);t.append(head);
 const body=create('tbody');rows.forEach(row=>{const tr=create('tr');keys.forEach(k=>tr.append(create('td',row[k])));body.append(tr);});t.append(body);root.append(t);
}
async function analyze(event){
 if(event)event.preventDefault();
 el('run').disabled=true;el('error').textContent='';
 try{
  const rows=[...el('editor').tBodies[0].rows].map(r=>Object.fromEntries([...r.querySelectorAll('input')].map(i=>[i.dataset.field,i.value])));
  const data={rows};for(const id of ['as_of','budget','tables','capacity'])if(el(id))data[id]=el(id).value;
  const response=await fetch('./api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const output=await response.json();if(!response.ok)throw new Error(output.error||'Analysis failed');
  result=output;const metrics=el('metrics');metrics.replaceChildren();
  result.metrics.forEach(m=>{const card=create('div');card.className='metric';card.append(create('small',m.label),create('strong',m.value));metrics.append(card);});
  table('primary',result.rows);table('secondary',result.secondary);el('note').textContent=result.notes;el('export').disabled=false;
 }catch(e){result=null;el('export').disabled=true;el('metrics').replaceChildren();el('primary').replaceChildren();el('secondary').replaceChildren();el('note').textContent='Review your input and try again.';el('error').textContent=e.message;}
 finally{el('run').disabled=false;}
}
async function init(){
 try{
  spec=await (await fetch('./spec.json')).json();
  const header=create('tr');spec.fields.forEach(f=>header.append(create('th',f[1])));header.append(create('th','Remove'));el('editor').tHead.append(header);
  if(spec.date)setting('as_of','Review date','2026-12-28');
  if(spec.budget)setting('budget','Trip budget (USD)','250');
  if(spec.capacity){setting('tables','Number of tables','3');setting('capacity','Seats per table','4');}
  el('form').addEventListener('submit',analyze);el('add').onclick=()=>addRow();el('sample').onclick=()=>{loadSample();analyze();};
  el('export').onclick=()=>{if(!result)return;const blob=new Blob([JSON.stringify(result,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=create('a');a.href=url;a.download=spec.slug+'-result.json';a.click();URL.revokeObjectURL(url);};
  loadSample();await analyze();
 }catch(e){el('error').textContent='Unable to initialize the demo app.';}
}
init();