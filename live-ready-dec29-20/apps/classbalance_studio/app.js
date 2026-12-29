"use strict";
const cfg=window.APP_CONFIG,$=s=>document.getElementById(s), el=(t,c="",v)=>{const x=document.createElement(t);if(c)x.className=c;if(v!==undefined)x.textContent=String(v);return x;};
let result;
const fields=$("fields");
for(const f of cfg.fields){const box=el("div","field"),label=el("label","",f.label),input=el(f.type==="select"?"select":"input");input.id=f.name;label.htmlFor=f.name;
if(f.type==="select"){for(const [v,n] of f.options){const o=el("option","",n);o.value=v;input.append(o)}}else{input.type="number";input.min=f.min;input.max=f.max;input.step=f.step;input.required=true}input.value=f.value;box.append(label,input);fields.append(box)}
function reset(){$("csv").value=cfg.csv;for(const f of cfg.fields)$(f.name).value=f.value;}
$("reset").addEventListener("click",()=>{reset();analyze()});
$("theme").addEventListener("click",()=>{const light=document.documentElement.dataset.theme!=="light";document.documentElement.dataset.theme=light?"light":"dark";$("theme").textContent=light?"Dark theme":"Light theme";try{localStorage.setItem("classbalance-studio-theme",light?"light":"dark")}catch{}});
try{if(localStorage.getItem("classbalance-studio-theme")==="light"){document.documentElement.dataset.theme="light";$("theme").textContent="Dark theme"}}catch{}
$("form").addEventListener("submit",e=>{e.preventDefault();analyze()});
function cell(v){return v===null||v===undefined?"—":String(v)}
function displayTable(i){const data=result.tables[i],wrap=$("table"),tab=$("tabs");for(const [k,b] of [...tab.children].entries()){b.setAttribute("aria-selected",String(k===i));b.classList.toggle("selected",k===i)}wrap.replaceChildren();const table=el("table"),thead=el("thead"),header=el("tr");for(const c of data.columns){const h=el("th","",c);h.scope="col";header.append(h)}thead.append(header);table.append(thead);const body=el("tbody");for(const row of data.rows){const r=el("tr");for(const value of row)r.append(el("td","",cell(value)));body.append(r)}table.append(body);wrap.append(table);wrap.setAttribute("aria-label",data.title)}
function display(data){result=data;$("summary").textContent=data.summary;$("metrics").replaceChildren();for(const m of data.metrics){const card=el("article","metric");card.append(el("span","",m.label),el("strong","",cell(m.value)),el("small","",m.detail||""));$("metrics").append(card)}
$("warnings").replaceChildren();for(const v of data.warnings)$("warnings").append(el("li","",v));const legend=$("legend");legend.replaceChildren();for(const [i,t] of data.legend.entries()){const part=el("span","legend");part.append(el("i",i?"b":"a"),el("span","",t));legend.append(part)}
$("chart").replaceChildren();const max=Math.max(0.00001,data.chart_max||0,...data.charts.flatMap(r=>[r.a,r.b]));for(const row of data.charts){const item=el("div","bar-row"),name=el("strong","",row.label);const pair=el("div","pair");for(const [i,v] of [row.a,row.b].entries()){const line=el("div","bar-line");const bar=el("progress",i?"b":"a");bar.max=max;bar.value=v;bar.setAttribute("aria-label",data.legend[i]+": "+v);line.append(bar,el("span","",cell(v)));pair.append(line)}item.append(name,pair);$("chart").append(item)}
$("tabs").replaceChildren();for(const [i,t] of data.tables.entries()){const b=el("button","tab",t.title);b.type="button";b.setAttribute("role","tab");b.addEventListener("click",()=>displayTable(i));$("tabs").append(b)}displayTable(0);$("download").disabled=false;}
async function analyze(){if($("run").disabled)return;const error=$("error");error.hidden=true;$("run").disabled=true;$("activity").textContent="Analyzing…";
const payload={csv:$("csv").value};for(const f of cfg.fields)payload[f.name]=$(f.name).value;
try{const response=await fetch("api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload)});const data=await response.json();if(!response.ok)throw Error(data.error||"Analysis failed");display(data);$("activity").textContent="Analysis complete";}catch(e){error.hidden=false;error.textContent=e.message;$("activity").textContent="Not updated"}finally{$("run").disabled=false}}
$("download").addEventListener("click",()=>{if(!result)return;const blob=new Blob([JSON.stringify(result,null,2)],{type:"application/json"}),url=URL.createObjectURL(blob),a=el("a");a.href=url;a.download=cfg.slug+"-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
reset();analyze();
