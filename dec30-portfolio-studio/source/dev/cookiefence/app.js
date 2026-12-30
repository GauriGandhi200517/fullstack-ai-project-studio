
"use strict";
const el=id=>document.getElementById(id);
const make=(tag,text)=>{const node=document.createElement(tag);if(text!==undefined)node.textContent=String(text);return node;};
let sample=null;
let controller=null;
let request=0;
async function analyze(){
 const version=++request;
 if(controller)controller.abort();
 controller=new AbortController();
 el("run").disabled=true;el("status").textContent="Checking…";
 try{
  const payload=JSON.parse(el("input").value);
  const resp=await fetch("/api/check",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),signal:controller.signal});
  const output=await resp.json();
  if(version!==request)return;
  if(!resp.ok) throw new Error(output.error||"Analysis failed");
  el("metrics").replaceChildren();
  for(const [key,value] of Object.entries(output.metrics)){
   const card=make("div");card.className="metric";card.append(make("span",key.replaceAll("_"," ")),make("strong",value));el("metrics").append(card);
  }
  el("heading").textContent=output.title;el("limitation").textContent=output.limitation;
  const table=make("table"),thead=make("thead"),hr=make("tr");
  for(const name of output.columns)hr.append(make("th",name));thead.append(hr);table.append(thead);
  const body=make("tbody");
  for(const values of output.rows){const row=make("tr");for(const value of values)row.append(make("td",value));body.append(row);}
  if(output.rows.length===0){const row=make("tr"),cell=make("td","No findings");cell.colSpan=output.columns.length;row.append(cell);body.append(row);}
  table.append(body);el("table").replaceChildren(table);el("status").textContent="Complete";
 }catch(err){
  if(version===request){el("status").textContent=err.message;el("heading").textContent="No current result";el("metrics").replaceChildren();el("table").replaceChildren();el("limitation").textContent="";}
 }finally{if(version===request)el("run").disabled=false;}
}
function applyTheme(){
 const light=document.documentElement.dataset.theme==="light";
 document.documentElement.dataset.theme=light?"dark":"light";
 el("theme").textContent=light?"Light mode":"Dark mode";
}
el("theme").addEventListener("click",applyTheme);
el("run").addEventListener("click",analyze);
el("reset").addEventListener("click",()=>{if(sample){el("input").value=JSON.stringify(sample,null,2);analyze();}});
fetch("/sample.json").then(r=>r.json()).then(data=>{sample=data;el("input").value=JSON.stringify(data,null,2);analyze();}).catch(()=>{el("status").textContent="Sample unavailable";});
