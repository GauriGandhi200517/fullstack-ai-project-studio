"use strict";
const $=id=>document.getElementById(id);
const node=(name,text,cls)=>{const el=document.createElement(name);if(text!==undefined)el.textContent=String(text);if(cls)el.className=cls;return el};
const display=v=>v===null?"Undefined":String(v);
let sample,result,slug;
$("theme").addEventListener("click",()=>{const alt=document.documentElement.dataset.theme==="light"?"dark":"light";document.documentElement.dataset.theme=alt;});
function brand(app){document.documentElement.style.setProperty("--accent",app.accent);document.documentElement.style.setProperty("--brand",app.dark)}
async function json(url,options){const r=await fetch(url,options);const data=await r.json();if(!r.ok)throw new Error(data.error||"Request failed");return data;}
async function init(){
 const apps=await json("/ml/catalog");
 slug=location.pathname.split("/")[3];
 if(!slug){for(const a of apps){const link=node("a");link.href="/ml/apps/"+a.slug;link.style.setProperty("--brand",a.dark);link.append(node("span",a.marker,"icon"),node("h2",a.name),node("p",a.subtitle),node("small","Open lab →"));$("hub").append(link)}return;}
 const app=apps.find(a=>a.slug===slug);if(!app)throw new Error("Unknown workflow.");
 brand(app);document.title=app.name+" | Gauri Gandhi";$("heading").textContent=app.name;$("subtitle").textContent=app.subtitle+" · "+app.purpose;$("eyebrow").textContent="APPLIED ML / "+app.marker;
 $("workspace").hidden=false;sample=await json("/ml/sample/"+slug);$("input").value=JSON.stringify(sample.input,null,2);
 await analyze();
}
function render(data){
 result=data;$("download").disabled=false;
 $("metrics").replaceChildren();for(const [k,v] of Object.entries(data.metrics)){const m=node("div",undefined,"metric");m.append(node("span",k),node("b",display(v)));$("metrics").append(m);}
 $("note").textContent=data.note;$("chart").replaceChildren();let mx=Math.max(1e-12,...data.chart.map(x=>Math.abs(x[1])));
 for(const [label,value] of data.chart){const line=node("div",undefined,"bar-row");const track=node("div",undefined,"bar-track");const bar=node("div",undefined,"bar"+(value<0?" negative":""));bar.style.width=(Math.abs(value)/mx*100)+"%";track.append(bar);line.append(node("span",label,"bar-label"),track,node("span",value,"bar-value"));$("chart").append(line)}
 $("table-head").replaceChildren();const tr=node("tr");for(const col of data.table.columns){tr.append(node("th",col))}$("table-head").append(tr);$("table-body").replaceChildren();
 for(const row of data.table.rows){const tr=node("tr");for(const v of row){tr.append(node("td",display(v)))}$("table-body").append(tr)}
}
async function analyze(){if(!slug)return;$("run").disabled=true;$("restore").disabled=true;$("status").className="";$("status").textContent="Calculating…";try{const parsed=JSON.parse($("input").value);const data=await json("/ml/api/"+slug,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(parsed)});render(data);$("status").textContent="Analysis completed."}catch(e){$("status").className="error";$("status").textContent=e.message+" — previous successful result retained."}finally{$("run").disabled=false;$("restore").disabled=false}}
$("run").addEventListener("click",analyze);$("restore").addEventListener("click",()=>{if(sample){$("input").value=JSON.stringify(sample.input,null,2);analyze()}});
$("download").addEventListener("click",()=>{if(!result)return;const url=URL.createObjectURL(new Blob([JSON.stringify(result,null,2)],{type:"application/json"}));const a=node("a");a.href=url;a.download=slug+"-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)});
init().catch(e=>{$("heading").textContent="Unable to load lab";$("subtitle").textContent=e.message});
