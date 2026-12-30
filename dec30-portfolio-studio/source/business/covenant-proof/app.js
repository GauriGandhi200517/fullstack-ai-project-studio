
'use strict';
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=text;if(cls)x.className=cls;return x};
const workspace=document.getElementById('workspace'),results=document.getElementById('results'),status=document.getElementById('status'),calc=document.getElementById('calculate');let config,state={},generation=0;
function sample(){return Object.fromEntries(config.sections.map(s=>[s.name,JSON.parse(JSON.stringify(s.rows))]))}
function emptyRow(section){return Object.fromEntries(section.fields.map(f=>[f.name,f.kind==='choice'?f.options[0]:'']))}
function render(){
 workspace.replaceChildren();for(const section of config.sections){
 const card=el('section',undefined,'block');const head=el('div',undefined,'blockhead');head.append(el('h2',section.label));const add=el('button','+ Add row');add.type='button';add.disabled=state[section.name].length>=section.max_rows;add.addEventListener('click',()=>{state[section.name].push(emptyRow(section));render()});if(section.max_rows>1)head.append(add);card.append(head);
 state[section.name].forEach((row,i)=>{const rec=el('div',undefined,'record');for(const f of section.fields){const label=el('label',f.label);let input;
 if(f.kind==='choice'){input=el('select');for(const v of f.options){const opt=el('option',v);opt.value=v;input.append(opt)}}else{input=el('input');input.type=({number:'number',int:'number',date:'date',optional_date:'date',datetime:'datetime-local'})[f.kind]||'text';if(f.kind==='number'||f.kind==='int'){input.min=0;input.max=1000000;input.step=f.kind==='int'?'1':'0.0001'}else input.maxLength=180}input.value=row[f.name];input.id=section.name+'-'+i+'-'+f.name;label.htmlFor=input.id;input.addEventListener('input',()=>{row[f.name]=input.value});label.append(input);rec.append(label)}
 if(section.max_rows>1){const remove=el('button','Remove','remove');remove.type='button';remove.setAttribute('aria-label','Remove row '+(i+1)+' from '+section.label);remove.addEventListener('click',()=>{state[section.name].splice(i,1);render()});rec.append(remove)}card.append(rec)});workspace.append(card)}
}
function renderResult(data){
 results.replaceChildren();results.append(el('h2','Review results'));const metrics=el('div',undefined,'metrics');for(const m of data.metrics){const box=el('article',undefined,'metric');box.append(el('span',m.label),el('strong',String(m.value)));metrics.append(box)}results.append(metrics);
 const wrap=el('div',undefined,'tableWrap'),table=el('table'),head=el('thead'),tr=el('tr');for(const h of data.headers)tr.append(el('th',h));head.append(tr);table.append(head);const body=el('tbody');for(const row of data.rows){const r=el('tr');for(const v of row)r.append(el('td',String(v)));body.append(r)}table.append(body);wrap.append(table);results.append(wrap,el('p',data.note,'note'));
}
async function calculate(){const id=++generation;calc.disabled=true;status.textContent='Analyzing…';results.replaceChildren();try{const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(state)});const data=await res.json();if(id!==generation)return;if(!res.ok)throw Error(data.error||'Analysis failed');renderResult(data);status.textContent='Review complete'}catch(e){if(id===generation)status.textContent=e.message||'Could not analyze'}finally{if(id===generation)calc.disabled=false}}
document.getElementById('theme').addEventListener('click',()=>{document.documentElement.dataset.theme=document.documentElement.dataset.theme==='dark'?'light':'dark'});
document.getElementById('reset').addEventListener('click',()=>{if(!config)return;generation++;calc.disabled=false;state=sample();render();results.replaceChildren();status.textContent='Example restored'});
calc.addEventListener('click',calculate);
(async()=>{try{config=await (await fetch('/config.json')).json();state=sample();render();status.textContent='Ready to analyze'}catch(e){status.textContent='Could not load configuration';calc.disabled=true}})();
