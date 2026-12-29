"use strict";
const spec={"fields": [["id", "Task ID", "text", ""], ["name", "Task name", "text", ""], ["duration", "Days", "number", "1"], ["deps", "Prerequisites", "text", ""]], "inputs": [], "example": {"rows": [{"id": "A", "name": "Discovery", "duration": 3, "deps": []}, {"id": "B", "name": "UX design", "duration": 5, "deps": ["A"]}, {"id": "C", "name": "API design", "duration": 4, "deps": ["A"]}, {"id": "D", "name": "Frontend", "duration": 7, "deps": ["B"]}, {"id": "E", "name": "Backend", "duration": 6, "deps": ["C"]}, {"id": "F", "name": "QA & release", "duration": 3, "deps": ["D", "E"]}]}, "maxRows": 40};
const sample=spec.example;
const el=(tag,cls,text)=>{const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=String(text);return n};
const form=document.getElementById('form'), editor=document.getElementById('editor'), rows=document.getElementById('rows'), fields=document.getElementById('fields'), status=document.getElementById('status'), metrics=document.getElementById('metrics'), detail=document.getElementById('detail'), run=document.getElementById('run');
function input(type,label,value,options){
  const n=el(type==='select'?'select':'input');if(type!=='select')n.type=type;
  n.setAttribute('aria-label',label);if(type==='select'){for(const opt of options){const o=el('option','',opt);o.value=opt;n.append(o)}}else if(type==='number'){n.step='1';n.min='0';n.max='10000'}
  n.value=value===undefined?'':String(value);return n;
}
const top=Object.create(null);
for(const [key,label,value] of spec.inputs){const wrapper=el('div','field'),l=el('label','',label),n=input('number',label,value);n.id='top-'+key;l.htmlFor=n.id;wrapper.append(l,n);fields.append(wrapper);top[key]=n}
const th=editor.querySelector('thead tr');for(const [key,label] of spec.fields)th.append(el('th','',label));th.append(el('th','','Remove'));
function addRow(data={}){
 if(rows.children.length>=spec.maxRows){showError('Row limit reached. Remove an item before adding more.');return}
 const tr=el('tr');for(const [key,label,type,placeholder] of spec.fields){const td=el('td');let value=data[key];if(Array.isArray(value))value=value.join(', ');let n=input(type,label,value===undefined?placeholder:value,['Must','Should','Could']);n.dataset.key=key;td.append(n);tr.append(td)}
 const cell=el('td');const remove=el('button','remove','Remove');remove.type='button';remove.setAttribute('aria-label','Remove row');remove.addEventListener('click',()=>{tr.remove();});cell.append(remove);tr.append(cell);rows.append(tr)
}
function loadExample(){rows.replaceChildren();for(const [k] of spec.inputs)top[k].value=sample[k];for(const r of sample.rows)addRow(r);status.hidden=true}
document.getElementById('add').addEventListener('click',()=>addRow());document.getElementById('sample').addEventListener('click',loadExample);document.getElementById('theme').addEventListener('click',()=>{const dark=document.documentElement.dataset.theme==='dark';document.documentElement.dataset.theme=dark?'light':'dark';document.getElementById('theme').textContent=dark?'Dark mode':'Light mode';document.getElementById('theme').setAttribute('aria-pressed',String(!dark))});
function readData(){
 const req={rows:[]};for(const [k] of spec.inputs)req[k]=top[k].value===''?null:Number(top[k].value);
 for(const tr of rows.children){let item={};for(const [key,,type] of spec.fields){let v=tr.querySelector('[data-key="'+key+'"]').value;item[key]=type==='number'?(v.trim()===''?null:Number(v)):key==='deps'?v.split(',').map(x=>x.trim()).filter(Boolean):v.trim()}req.rows.push(item)}
 return req;
}
function metric(label,value,note){const m=el('article','metric');m.append(el('div','metric-label',label),el('div','metric-value',value),el('div','metric-note',note));metrics.append(m)}
function section(title,description){const s=el('section','panel result-panel');s.append(el('h2','',title),el('p','help',description));detail.append(s);return s}
function table(headers,data){const scroll=el('div','scroll'),t=el('table'),h=el('thead'),row=el('tr');for(const x of headers)row.append(el('th','',x));h.append(row);t.append(h);let b=el('tbody');for(const line of data){let r=el('tr');for(const x of line)r.append(el('td','',x));b.append(r)}if(!data.length){let r=el('tr'),c=el('td','empty','No items');c.colSpan=headers.length;r.append(c);b.append(r)}t.append(b);scroll.append(t);return scroll}
function showError(message){status.textContent=message;status.hidden=false}
async function analyze(){run.disabled=true;status.hidden=true;try{
 const response=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(readData())});
 const data=await response.json();if(!response.ok)throw new Error(data.error||'Analysis failed');
 metrics.replaceChildren();detail.replaceChildren();render(data);
 }catch(error){metrics.replaceChildren();detail.replaceChildren();showError(error instanceof Error?error.message:'Unable to analyze')}finally{run.disabled=false}}
form.addEventListener('submit',e=>{e.preventDefault();analyze()});loadExample();analyze();
function render(r){
  metric('Project duration',r.duration+' days','Earliest finish');metric('Critical tasks',r.critical,'Zero scheduling slack');metric('Flexible tasks',r.flexible,'Positive slack');
  let wrap=section('Critical-path timeline','Bars show task duration relative to the project horizon; labels identify earliest start and finish. Amber marks zero-slack work.');
  for(const t of r.timeline){
    const lane=el('div','lane'), name=el('div','lane-name',t.id+' · '+t.name), track=el('div','track');
    const bar=el('progress',t.critical?'critical':'flexible');bar.max=r.duration;bar.value=t.duration;bar.setAttribute('aria-label',t.name+' duration '+t.duration+' days');
    // native progress uses no inline styling; offset shown as explicit labels
    const caption=el('span','lane-detail','Day '+t.early+' → '+t.finish+' | '+t.slack+'d slack');lane.append(name,track,caption);track.append(bar);wrap.append(lane);
  }
  const second=section('Schedule details','Earliest and latest starts are calculated with forward and backward passes.');
  second.append(table(['ID','Task','Prerequisites','Start','Finish','Latest start','Slack'],r.timeline.map(t=>[t.id,t.name,t.deps.join(', ')||'None',t.early,t.finish,t.late,t.slack])));
}
