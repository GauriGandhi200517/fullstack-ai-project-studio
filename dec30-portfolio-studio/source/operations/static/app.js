'use strict';
const $=(id)=>document.getElementById(id);
const create=(tag, text, cls)=>{const el=document.createElement(tag);if(text!==undefined&&text!==null)el.textContent=String(text);if(cls)el.className=cls;return el};
const status=(msg,error=false)=>{const s=$('status');s.textContent=msg;s.classList.toggle('status-error',error)};
const theme=$('theme');let selected='dark';try{selected=localStorage.getItem('ops-lab-theme')||'dark'}catch{}
if(!['dark','light','contrast'].includes(selected))selected='dark';
theme.value=selected;document.documentElement.dataset.theme=selected;
theme.addEventListener('change',()=>{document.documentElement.dataset.theme=theme.value;try{localStorage.setItem('ops-lab-theme',theme.value)}catch{}});
async function getJson(url,options){const reply=await fetch(url,options);const data=await reply.json();if(!reply.ok)throw Error(data.error||'Request failed');return data}
async function catalog(){
 try{const data=await getJson('/api/catalog');$('catalog').replaceChildren();for(const app of data.apps){const a=create('a',null,'card');a.href='/app/'+app.slug;a.append(create('span',app.mark,'logo'),create('span',app.category,'eyebrow'),create('h2',app.name),create('p',app.description),create('strong','Open application →'));$('catalog').append(a)}status(data.apps.length+' independent analytical workflows · Local demo collection');}
 catch(e){status('Unable to load application directory.',true)}
}
let meta,slug;let editing=false;const scalarInputs=new Map();const tables=new Map();
function control(field,value){
 let el;
 if(field.kind==='select'){el=create('select');for(const v of field.options){const o=create('option',v);o.value=v;el.append(o)}}
 else{el=create('input');el.type=field.kind==='number'?'number':'text';if(field.kind==='number')el.step='any';else{el.maxLength=100;if(field.kind==='date')el.placeholder='2026-12-30T09:00Z'}}
 el.value=value??(field.kind==='number'?0:field.kind==='select'?field.options[0]:'');el.required=true;
 el.setAttribute('aria-label',field.label);
 return el;
}
function readControl(input,field){return field.kind==='number'?(input.value.trim()===''?null:Number(input.value)):input.value}
function addRow(tbl, data={}){
 if(tbl.rows.length>=100){status('Rows limited to 100 per table.',true);return}
 const row=create('tr');const controls=new Map();
 const num=create('td',tbl.rows.length+1,'row-number');row.append(num);
 for(const f of tbl.meta.fields){const cell=create('td'),input=control(f,data[f.name]);controls.set(f.name,input);cell.append(input);row.append(cell)}
 const last=create('td'),remove=create('button','×','remove');remove.type='button';remove.setAttribute('aria-label','Remove '+tbl.meta.title+' row '+(tbl.rows.length+1));last.append(remove);row.append(last);
 const record={row,controls,num,remove};tbl.rows.push(record);tbl.body.append(row);
 remove.addEventListener('click',()=>{tbl.rows=tbl.rows.filter(x=>x!==record);row.remove();tbl.rows.forEach((x,index)=>{x.num.textContent=String(index+1);x.remove.setAttribute('aria-label','Remove '+tbl.meta.title+' row '+(index+1))})});
}
function resetEditor(){
 const sample=JSON.parse(JSON.stringify(meta.sample));scalarInputs.clear();tables.clear();$('scalar-fields').replaceChildren();$('tables').replaceChildren();
 for(const field of meta.scalars){const label=create('label',field.label),input=control(field,sample[field.name]);label.append(input);scalarInputs.set(field.name,input);$('scalar-fields').append(label)}
 for(const def of meta.tables){
  const section=create('section'),head=create('div',null,'section-header'),h=create('h3',def.title),add=create('button','+ Add row');add.type='button';head.append(h,add);section.append(head);
  const scroll=create('div',null,'scroll'),table=create('table'),thead=create('thead'),tr=create('tr');tr.append(create('th','#'));for(const f of def.fields)tr.append(create('th',f.label));tr.append(create('th','Remove'));thead.append(tr);table.append(thead);
  const tbody=create('tbody');table.append(tbody);scroll.append(table);section.append(scroll);$('tables').append(section);
  const t={meta:def,body:tbody,rows:[]};tables.set(def.name,t);for(const r of sample[def.name]||[])addRow(t,r);add.addEventListener('click',()=>addRow(t));
 }
}
function readInput(){const d={};for(const f of meta.scalars)d[f.name]=readControl(scalarInputs.get(f.name),f);
 for(const t of tables.values())d[t.meta.name]=t.rows.map(rec=>Object.fromEntries(t.meta.fields.map(f=>[f.name,readControl(rec.controls.get(f.name),f)])));return d;}
function showResult(d){
 $('metrics').replaceChildren();$('visual').replaceChildren();$('results-table').replaceChildren();$('notes').replaceChildren();
 for(const m of d.metrics){const node=create('div',null,'metric'+(String(m.value).length>16?' long':''));node.append(create('small',m.label),create('strong',m.value));$('metrics').append(node)}
 if(d.series?.length){const h=create('h3','Comparison');const chart=create('div',null,'chart');const max=Math.max(1,...d.series.map(x=>x.value));for(const item of d.series.slice(0,100)){const row=create('div',null,'chart-row');let progress=create('progress');progress.max=max;progress.value=item.value;progress.setAttribute('aria-label',item.label+': '+item.value);row.append(create('span',item.label),progress,create('span',Number(item.value.toFixed(2))));chart.append(row)}$('visual').append(h,chart)}
 const head=create('thead'),tr=create('tr');for(const h of d.headers)tr.append(create('th',h));head.append(tr);$('results-table').append(head);
 const body=create('tbody');for(const dataRow of d.rows){const row=create('tr');dataRow.forEach((v,i)=>row.append(create('td',v,i===dataRow.length-1?'outcome':'')));body.append(row)}$('results-table').append(body);
 for(const note of d.notes)$('notes').append(create('li',note));status('Scenario evaluated · '+d.rows.length+' result rows');
}
async function analyze(data){
 if(editing)return;editing=true;$('run').disabled=true;
 try{status('Analyzing…');const d=await getJson('/api/analyze/'+slug,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});showResult(d)}
 catch(e){$('metrics').replaceChildren();$('visual').replaceChildren();$('results-table').replaceChildren();$('notes').replaceChildren();status('Validation: '+e.message,true)}
 finally{$('run').disabled=false;editing=false}
}
async function tool(){
 slug=location.pathname.split('/').pop();document.documentElement.dataset.slug=slug;
 try{meta=await getJson('/api/meta/'+slug);document.title=meta.name+' | Gauri Gandhi';$('mark').textContent=meta.mark;$('brand').textContent=meta.name;$('category').textContent=meta.category;$('eyebrow').textContent=meta.category+' · scenario workspace';$('app-name').textContent=meta.name;$('description').textContent=meta.description;for(const s of meta.steps)$('steps').append(create('li',s));resetEditor();
 $('input-form').addEventListener('submit',e=>{e.preventDefault();analyze(readInput())});
 $('reset').addEventListener('click',()=>{resetEditor();if(!editing)analyze(readInput())});
 await analyze(readInput());
 }catch(e){status('Unable to load workspace: '+e.message,true)}
}
if($('catalog'))catalog();else tool();
