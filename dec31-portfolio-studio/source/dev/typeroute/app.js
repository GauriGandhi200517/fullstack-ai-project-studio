"use strict";
const $=id=>document.getElementById(id);
let fixture=null,latest=null;
const clear=el=>el.replaceChildren();
const element=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
function render(data){
 latest=data;clear($("metrics"));clear($("table"));$("status").className="help";$("status").textContent=data.note||"Analysis complete.";
 for(const [k,v] of Object.entries(data.metrics)){const card=element("article");card.append(element("strong",String(v)),element("span",k));$("metrics").append(card);}
 const rows=data.rows||[];if(rows.length){const columns=Object.keys(rows[0]);const head=element("thead"),hr=element("tr");for(const col of columns)hr.append(element("th",col));head.append(hr);$("table").append(head);const body=element("tbody");for(const row of rows){const tr=element("tr");for(const col of columns){const value=row[col];let s=value===null?"—":typeof value==="object"?JSON.stringify(value):String(value??"");let cls=/^(valid|match|accepted|allow|applied|passed|fits|mapped)$/.test(s)?"good":/^(invalid|mismatch|rejected|deny|beyond deadline|fallback)$/.test(s)?"bad":"";tr.append(element("td",s,cls));}body.append(tr);}$("table").append(body);}
 else {$("table").append(element("caption","No records to display."));}
 $("raw").hidden=data.output===undefined;$("rawLabel").hidden=data.output===undefined;$("raw").textContent=typeof data.output==="string"?data.output:JSON.stringify(data.output,null,2);
 $("download").disabled=false;
}
async function run(){
 $("run").disabled=true;$("status").className="help";$("status").textContent="Working locally…";
 try {let body=JSON.parse($("input").value);const res=await fetch(document.body.dataset.api||"api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body)});const data=await res.json();if(!res.ok)throw Error(data.error||"Analysis rejected");render(data);}
 catch(e){latest=null;clear($("table"));clear($("metrics"));$("raw").hidden=true;$("rawLabel").hidden=true;$("status").className="error";$("status").textContent=e.message;$("download").disabled=true;}
 finally {$("run").disabled=false;}
}
async function boot(){try{const r=await fetch(document.body.dataset.sample||"sample.json");if(!r.ok)throw Error("Sample unavailable");fixture=await r.json();$("input").value=JSON.stringify(fixture,null,2);await run();}catch(e){$("status").textContent=e.message;}}
$("run").addEventListener("click",run);$("reset").addEventListener("click",()=>{if(fixture){$("input").value=JSON.stringify(fixture,null,2);run();}});
$("theme").addEventListener("click",()=>{const isDark=document.body.classList.toggle("dark");$("theme").textContent=isDark?"Light theme":"Dark theme";$("theme").setAttribute("aria-pressed",String(isDark));});
$("download").addEventListener("click",()=>{if(!latest)return;const url=URL.createObjectURL(new Blob([JSON.stringify(latest,null,2)],{type:"application/json"}));const a=element("a");a.href=url;a.download="analysis.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1500);});boot();