'use strict';
const el=id=>document.getElementById(id);
const path=location.pathname.split('/').filter(Boolean);
const slug=document.body.dataset.slug||path[1];
const base=document.body.dataset.base||'';
let config=null,report=null,generation=0;
const element=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);return n};
const fmt=v=>typeof v==='number'?v.toLocaleString('en-IN',{maximumFractionDigits:4}):String(v);
const status=(text,error=false)=>{el('status').textContent=text;el('status').classList.toggle('error',error)};
function field(f,v){
 let input;
 if(f.type==='select'){input=element('select'); for(const s of f.choices){const o=element('option',s);o.value=s;input.append(o)}}
 else{input=element('input');input.type=f.type==='number'?'number':f.type;input.maxLength=120;if(f.type==='number')input.step='any'}
 input.required=true;input.name=f.key;input.setAttribute('aria-label',f.label);input.value=v??(f.type==='select'?f.choices[0]:'');
 return input
}
function cell(row,tag,text){const c=element(tag,text);row.append(c);return c}
function setSettings(values){const node=el('settings');node.replaceChildren();config.settings.forEach(f=>{const l=element('label',f.label);l.append(field(f,values[f.key]));node.append(l)})}
function invalidate(){generation++;report=null;el('export').disabled=true;render(null);status('Inputs changed. Analyze to refresh the report.')}
function addRow(data={}){
 const body=el('inputs').tBodies[0];if(body.children.length>=40){status('Maximum 40 rows',true);return}
 const tr=element('tr');config.fields.forEach(f=>cell(tr,'td').append(field(f,data[f.key])));
 const rm=element('button','Remove');rm.type='button';rm.setAttribute('aria-label','Remove row');rm.addEventListener('click',()=>{if(body.children.length>1){tr.remove();invalidate()}else status('Keep at least one row.',true)});cell(tr,'td').append(rm);body.append(tr)
}
function setSample(){generation++;setSettings(config.sample);const table=el('inputs');const h=element('tr');config.fields.forEach(f=>cell(h,'th',f.label));cell(h,'th','');table.tHead.replaceChildren(h);table.tBodies[0].replaceChildren();config.sample.rows.forEach(addRow);report=null;el('export').disabled=true;render(null);status('Synthetic sample loaded. Edit any field, or analyze.')}
function payload(){const p={};config.settings.forEach(f=>p[f.key]=el('settings').querySelector('[name="'+f.key+'"]').value);p.rows=[...el('inputs').tBodies[0].children].map(tr=>Object.fromEntries(config.fields.map(f=>[f.key,tr.querySelector('[name="'+f.key+'"]').value])));return p}
function render(r){
 const m=el('metrics'),ch=el('chart'),table=el('results'),notes=el('notes');
 m.replaceChildren();ch.replaceChildren();table.tHead.replaceChildren();table.tBodies[0].replaceChildren();notes.replaceChildren();if(!r)return
 for(const [label,v] of r.metrics){const n=element('div');n.className='metric';n.append(element('span',label),element('b',fmt(v)));m.append(n)}
 const max=Math.max(1,...r.chart.values.map(v=>Math.abs(v)));r.chart.labels.forEach((s,i)=>{const line=element('div');line.className='barline';const track=element('div');track.className='track';const b=element('div');b.className='bar'+(r.chart.values[i]<0?' negative':'');b.style.width=(Math.abs(r.chart.values[i])/max*100)+'%';track.append(b);line.append(element('label',s),track,element('span',fmt(r.chart.values[i])));ch.append(line)});ch.append(element('legend','Bars show absolute magnitude; red = negative.'))
 const head=element('tr');r.columns.forEach(s=>cell(head,'th',s));table.tHead.append(head);r.rows.forEach(a=>{const row=element('tr');a.forEach(v=>cell(row,'td',fmt(v)));table.tBodies[0].append(row)});r.notes.forEach(s=>notes.append(element('li',s)));
}
async function run(e){if(e)e.preventDefault();const requestGeneration=++generation;el('run').disabled=true;report=null;el('export').disabled=true;render(null);status('Analyzing…');try{
 const res=await fetch(base+'/api/'+slug,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});const data=await res.json();if(requestGeneration!==generation)return;if(!res.ok)throw Error(data.error||'Analysis rejected');report=data;render(data);el('export').disabled=false;status('Report ready • '+data.rows.length+' result rows');
 }catch(e){if(requestGeneration===generation)status(e.message,true)}finally{el('run').disabled=false}}
function csvCell(v){let s=String(v);if(typeof v==='string'&&/^\s*[=+\-@\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
function exportCsv(){if(!report)return;const lines=[report.columns,...report.rows].map(row=>row.map(csvCell).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob([lines],{type:'text/csv;charset=utf-8'}));const a=element('a');a.href=url;a.download=slug+'-results.csv';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}
(async()=>{try{const r=await fetch(base+'/sample/'+slug);if(!r.ok)throw Error('Unknown workflow');config=await r.json();document.title=config.title+' • Business Lab';document.body.dataset.mode=config.mode;document.documentElement.style.setProperty('--accent',config.accent);el('title').textContent=config.title;el('subtitle').textContent=config.subtitle;el('symbol').textContent=config.icon;el('purpose').textContent=config.purpose;el('sample').addEventListener('click',setSample);el('add').addEventListener('click',()=>{addRow();invalidate()});el('editor').addEventListener('input',invalidate);el('editor').addEventListener('submit',run);el('export').addEventListener('click',exportCsv);setSample();await run()}catch(e){status(e.message,true)}})();
