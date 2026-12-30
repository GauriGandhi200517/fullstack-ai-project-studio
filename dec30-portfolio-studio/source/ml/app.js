"use strict";
const e=id=>document.getElementById(id);
const theme=e("theme");
let dark=false;
try{dark=localStorage.getItem("evidence-theme")==="dark"}catch{}
const setTheme=()=>{document.documentElement.dataset.theme=dark?"dark":"light";theme.textContent=dark?"Light theme":"Dark theme";theme.setAttribute("aria-pressed",String(dark))};
setTheme();theme.addEventListener("click",()=>{dark=!dark;setTheme();try{localStorage.setItem("evidence-theme",dark?"dark":"light")}catch{}});
const main=document.querySelector("main[data-slug]");
if(main){
const slug=main.dataset.slug;let last=null,request=0;
const feedback=(m,bad=false)=>{e("feedback").textContent=m;e("feedback").className=bad?"error":""};
const make=(tag,value)=>{const t=document.createElement(tag);t.textContent=value===null?"—":String(value);return t};
const show=data=>{
const metrics=e("metrics");metrics.replaceChildren();
for(const [k,v] of Object.entries(data.metrics)){const t=make("div","");t.className="metric";t.append(make("small",k),make("strong",v));metrics.append(t)}
const head=e("table").tHead,body=e("table").tBodies[0];head.replaceChildren();body.replaceChildren();
const tr=make("tr","");for(const c of data.columns)tr.append(make("th",c));head.append(tr);
for(const row of data.rows){const r=make("tr","");for(const cell of row)r.append(make("td",cell));body.append(r)}
e("notes").textContent=data.notes;last=data;e("export").disabled=false;
};
const run=async()=>{
const id=++request;last=null;e("export").disabled=true;e("run").disabled=true;feedback("Calculating…");
try{const p=JSON.parse(e("payload").value);const r=await fetch("/api/"+slug,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(p)});const d=await r.json();if(id!==request)return;if(!r.ok)throw new Error(d.error||"Calculation failed");show(d);feedback("Analysis complete. Review the assumptions below.")}catch(err){if(id===request){e("metrics").replaceChildren();e("table").tHead.replaceChildren();e("table").tBodies[0].replaceChildren();e("notes").textContent="";feedback(err instanceof SyntaxError?"Invalid JSON. Check punctuation and quotes.":String(err.message),true)}}finally{if(id===request)e("run").disabled=false}
};
const sample=async()=>{++request;try{const r=await fetch("/sample/"+slug);if(!r.ok)throw new Error("Sample unavailable");e("payload").value=JSON.stringify(await r.json(),null,2);await run()}catch(err){feedback("Sample unavailable",true);e("run").disabled=false}};
e("run").addEventListener("click",run);e("sample").addEventListener("click",sample);e("payload").addEventListener("input",()=>{++request;last=null;e("run").disabled=false;e("export").disabled=true;e("metrics").replaceChildren();e("table").tHead.replaceChildren();e("table").tBodies[0].replaceChildren();e("notes").textContent="";feedback("Input changed. Analyze again.")});
e("export").disabled=true;e("export").addEventListener("click",()=>{if(!last)return;const url=URL.createObjectURL(new Blob([JSON.stringify(last,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=slug+"-results.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
sample();
}
