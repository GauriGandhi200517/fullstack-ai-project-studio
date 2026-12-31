"use strict";
const $=id=>document.getElementById(id), base=document.body.dataset.base, slug=document.body.dataset.slug;
let fixture=null, current=null, schema=null, jsonMode=false, output=null, busy=false;
const el=(tag,text,cls)=>{const x=document.createElement(tag);if(text!==undefined)x.textContent=String(text);if(cls)x.className=cls;return x;};
const clone=x=>JSON.parse(JSON.stringify(x));
const human=s=>s.replaceAll("_"," ").replace(/^./,x=>x.toUpperCase());
const clear=x=>x.replaceChildren();
function error(msg){$("error").hidden=!msg;$("error").textContent=msg||"";}
function control(key,value){
  const box=el("div");const l=el("label",human(key));const input=el(typeof value==="object"?"textarea":"input");
  const id="input-"+Math.random().toString(36).slice(2);input.id=id;l.htmlFor=id;
  if(typeof value==="number"){input.type="number";input.step="any";input.value=String(value);}
  else if(typeof value==="boolean"){input.type="checkbox";input.checked=value;}
  else if(typeof value==="object"){input.rows=4;input.value=JSON.stringify(value,null,2);input.spellcheck=false;}
  else {input.type="text";input.value=value??"";input.maxLength=1000;}
  box.append(l,input);
  return {box,read(){if(typeof value==="number"){if(input.value.trim()===""||!Number.isFinite(Number(input.value)))throw Error(human(key)+": enter a valid number");return Number(input.value);}
    if(typeof value==="boolean")return input.checked;
    if(typeof value==="object"){try{return JSON.parse(input.value)}catch{throw Error(human(key)+": invalid JSON");}}
    return input.value;}};
}
let readers={};
function renderFields(data){
  const destination=$("fields");clear(destination);readers={}; const scalars=el("div",undefined,"scalar-grid");destination.append(scalars);
  for(const [key,value] of Object.entries(data)){
    const model=schema[key];
    if(Array.isArray(value)&&Array.isArray(model)&&model.length&&typeof model[0]==="object"&&model[0]!==null&&!Array.isArray(model[0])){
      const section=el("section",undefined,"field-group");const head=el("div",undefined,"group-head");head.append(el("h3",human(key)));const add=el("button","＋ Add row","secondary");add.type="button";head.append(add);section.append(head);destination.append(section);const records=el("div");section.append(records);
      const entries=[];let sample=model[0];
      const insert=(row)=>{const div=el("div",undefined,"record"),header=el("div",undefined,"record-head"),count=el("span","Record");const del=el("button","Remove","secondary");del.type="button";header.append(count,del);div.append(header);const fields={}; for(const [k,v] of Object.entries({...sample,...row})){const c=control(k,v);fields[k]=c.read;div.append(c.box)}const ref={div,fields};entries.push(ref);records.append(div);del.addEventListener("click",()=>{entries.splice(entries.indexOf(ref),1);div.remove()});}
      value.forEach(insert);add.addEventListener("click",()=>{if(entries.length>=200){error("Row limit reached");return;}insert(clone(sample));});
      readers[key]=()=>entries.map(entry=>Object.fromEntries(Object.entries(entry.fields).map(([k,r])=>[k,r()])));
    }else{const c=control(key,value);readers[key]=c.read;(typeof value==="object"?destination:scalars).append(c.box);}
  }
}
function collect(){return Object.fromEntries(Object.entries(readers).map(([key,read])=>[key,read()]));}
function mode(next){if(next===jsonMode)return;try{error("");if(next){current=collect();$("raw").value=JSON.stringify(current,null,2);}else{current=JSON.parse($("raw").value);if(!current||typeof current!=="object"||Array.isArray(current))throw Error("Input must be a JSON object");renderFields(current);}jsonMode=next;$("fields").hidden=next;$("json-wrap").hidden=!next;$("form-mode").setAttribute("aria-pressed",String(!next));$("json-mode").setAttribute("aria-pressed",String(next));}catch(e){error(e.message);}}
function reset(){if(!fixture||busy)return;current=clone(fixture);renderFields(current);$("raw").value=JSON.stringify(current,null,2);error("");$("status").textContent="Sample ready"; }
function renderResult(data){output=data;clear($("metrics"));clear($("chart"));clear($("cols"));clear($("rows"));clear($("notes"));$("intro-result").hidden=true;
 for(const {label,value} of data.metrics){const card=el("div",undefined,"metric");card.append(el("span",value,"metric-value"),el("span",label,"metric-label"));$("metrics").append(card);}
 const values=data.chart.map(x=>Math.abs(Number(x.value))).filter(Number.isFinite);const max=Math.max(1,...values);
 for(const item of data.chart.slice(0,100)){const row=el("div",undefined,"bar-row");const meter=el("progress");meter.max=max;meter.value=Math.abs(Number(item.value));meter.setAttribute("aria-label",String(item.label));row.append(el("span",item.label),meter,el("span",item.value));$("chart").append(row);}
 const tr=el("tr");for(const name of data.columns)tr.append(el("th",name));$("cols").append(tr);for(const r of data.rows){const tr=el("tr");for(const v of r)tr.append(el("td",v));$("rows").append(tr);}
 $("table-wrap").hidden=false;for(const note of data.notes)$("notes").append(el("li",note));$("export").disabled=false;
}
$("scenario").addEventListener("submit",async ev=>{ev.preventDefault();if(busy)return;try{error("");const payload=jsonMode?JSON.parse($("raw").value):collect();busy=true;$("analyze").disabled=true;$("status").textContent="Analyzing…";const response=await fetch(base+"/api/"+slug,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok)throw Error(data.error||"Analysis failed");renderResult(data);$("status").textContent="Complete";}catch(e){error(e.message);$("status").textContent="Scenario needs review";}finally{busy=false;$("analyze").disabled=false;}});
$("reset").addEventListener("click",reset);$("form-mode").addEventListener("click",()=>mode(false));$("json-mode").addEventListener("click",()=>mode(true));$("theme").addEventListener("click",()=>{const active=document.documentElement.dataset.theme!=="dark";document.documentElement.dataset.theme=active?"dark":"light";$("theme").setAttribute("aria-pressed",String(active));});
$("export").addEventListener("click",()=>{if(!output)return;const a=el("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(output,null,2)],{type:"application/json"}));a.download=slug+"-result.json";a.click();URL.revokeObjectURL(a.href);});
fetch(base+"/sample/"+slug).then(r=>{if(!r.ok)throw Error("Sample unavailable");return r.json();}).then(d=>{fixture=clone(d);schema=clone(d);reset();$("analyze").disabled=false;}).catch(e=>{error(e.message);$("status").textContent="Sample unavailable";});
