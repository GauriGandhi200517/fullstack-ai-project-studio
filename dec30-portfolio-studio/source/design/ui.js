"use strict";
const q=id=>document.getElementById(id);
const element=(tag,text)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=String(text);return el};
function themeInit(){const b=q("theme");if(!b)return;let dark=false;try{dark=localStorage.getItem("designlab-theme")==="dark"}catch{}const apply=()=>{document.body.classList.toggle("dark",dark);b.textContent=dark?"Day theme":"Night theme";b.setAttribute("aria-pressed",String(dark))};apply();b.addEventListener("click",()=>{dark=!dark;apply();try{localStorage.setItem("designlab-theme",dark?"dark":"light")}catch{}})}
themeInit();
const slug=document.documentElement.dataset.app;
if(slug){
 let config=null,last=null,running=false;
 const table=q("input"),head=table.querySelector("thead"),body=table.querySelector("tbody"),err=q("error");
 const clearResult=()=>{last=null;q("export").disabled=true;q("stats").replaceChildren();q("report").replaceChildren();q("notes").replaceChildren()};
 function row(data){
  const tr=element("tr");for(const f of config.fields){
   const td=element("td"),input=element(f.type==="select"?"select":"input");input.dataset.field=f.key;input.setAttribute("aria-label",f.label);
   if(f.type==="select"){for(const v of f.options){let op=element("option",v);op.value=v;input.append(op)}}else {input.type=f.type;input.maxLength=300;if(f.type==="number")input.step="any"}
   input.value=data[f.key]??(f.options?f.options[0]:""); input.addEventListener("input",()=>{clearResult();err.textContent=""}); td.append(input);tr.append(td)
  }
  const td=element("td"),del=element("button","Remove");del.type="button";del.setAttribute("aria-label","Remove this input row");del.addEventListener("click",()=>{if(body.children.length>1){tr.remove();clearResult()}else err.textContent="Keep at least one row."});td.append(del);tr.append(td);body.append(tr)
 }
 function fill(sample){
  body.replaceChildren();for(const d of sample)row(d);clearResult();err.textContent=""
 }
 function readRows(){
  return Array.from(body.children).map(tr=>{const d={};for(const input of tr.querySelectorAll("[data-field]")){if(input.value.trim()==="")throw new Error("Every cell needs a value.");d[input.dataset.field]=input.type==="number"?Number(input.value):input.value}return d})
 }
 function report(value){
  q("stats").replaceChildren(...value.stats.map(s=>{let x=element("div");x.className="stat";x.append(element("small",s.label),element("strong",s.value));return x}));
  const th=element("thead"),hr=element("tr");for(const column of value.columns)hr.append(element("th",column));th.append(hr);
  const tb=element("tbody");for(const columns of value.rows){const r=element("tr");for(const value of columns)r.append(element("td",value));tb.append(r)}q("report").replaceChildren(th,tb);
  q("notes").replaceChildren(...value.notes.map(v=>element("li",v)));last=value;q("export").disabled=false
 }
 async function run(){
  if(running||!config)return;
  running=true;q("run").disabled=true;err.textContent="";clearResult();
  try{
   const rows=readRows(),encoded=JSON.stringify({rows});
   const response=await fetch("/api/"+slug,{method:"POST",headers:{"Content-Type":"application/json"},body:encoded,credentials:"same-origin"});
   const value=await response.json();if(!response.ok)throw new Error(value.error||"Analysis failed.");
   // Ignore stale requests when the user edited the worksheet during analysis.
   if(JSON.stringify({rows:readRows()})!==encoded)throw new Error("Worksheet changed; analyze it again.");
   report(value)
  }catch(e){err.textContent=e.message||"Analysis failed."}finally{running=false;q("run").disabled=false}
 }
 q("run").addEventListener("click",run);
 q("sample").addEventListener("click",()=>{if(config)fill(config.sample)});
 q("add").addEventListener("click",()=>{if(!config)return;if(body.children.length>=60){err.textContent="Maximum 60 rows.";return}row({});clearResult()});
 q("export").addEventListener("click",()=>{if(!last)return;const blob=new Blob([JSON.stringify(last,null,2)],{type:"application/json"});const u=URL.createObjectURL(blob),a=element("a");a.href=u;a.download=slug+"-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000)});
 (async()=>{try{const resp=await fetch("/catalog/"+slug,{credentials:"same-origin"});if(!resp.ok)throw new Error("Worksheet unavailable.");config=await resp.json();const tr=element("tr");for(const f of config.fields)tr.append(element("th",f.label));tr.append(element("th","Row"));head.append(tr);fill(config.sample);await run()}catch(e){err.textContent=e.message}})()
}
