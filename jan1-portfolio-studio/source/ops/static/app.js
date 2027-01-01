"use strict";
const $=id=>document.getElementById(id);
const root=document.documentElement;
try {root.dataset.theme=localStorage.getItem("opslab-theme")||"dark";}catch{root.dataset.theme="dark";}
$("theme").addEventListener("click",()=>{root.dataset.theme=root.dataset.theme==="light"?"dark":"light";try{localStorage.setItem("opslab-theme",root.dataset.theme);}catch{}});
const main=$("app");
if(main) {
 let cfg=null, inputs=new Map(), current=null, request=0;
 const elem=(tag,txt)=>{const e=document.createElement(tag);if(txt!==undefined)e.textContent=String(txt);return e;};
 function input(field,val) {
  let e=elem("input");e.type=field.type;e.setAttribute("aria-label",field.label);e.maxLength=80;
  if(field.type==="number"){e.step=String(field.step);e.required=true;}
  e.value=val??"";return e;
 }
 function render(){
  $("inputs").replaceChildren();inputs=new Map();
  const params=elem("div");params.className="params";let p={};
  for(const f of cfg.params){let label=elem("label",f.label),e=input(f,cfg.sample[f.key]);label.append(e);params.append(label);p[f.key]=e;}
  $("inputs").append(params);inputs.set("params",p);
  for(const group of cfg.groups){
   const sec=elem("section");sec.className="grid-section";sec.append(elem("h3",group.label));
   const wrap=elem("div");wrap.className="table-wrap";let table=elem("table"),head=elem("thead"),tr=elem("tr");
   for(const f of group.fields)tr.append(elem("th",f.label));tr.append(elem("th","Action"));head.append(tr);table.append(head);
   const body=elem("tbody"), refs=[];
   function add(data){if(refs.length>=200)return;let tr=elem("tr"),r={};
     for(const f of group.fields){const td=elem("td"), e=input(f,data[f.key]);r[f.key]=e;td.append(e);tr.append(td);}
     const td=elem("td"),button=elem("button","Remove");button.type="button";button.addEventListener("click",()=>{let i=refs.indexOf(r);if(i>=0)refs.splice(i,1);tr.remove();});td.append(button);tr.append(td);refs.push(r);body.append(tr);
   }
   for(const row of cfg.sample[group.key])add(row);
   table.append(body);wrap.append(table);sec.append(wrap);
   const plus=elem("button","+ Add row");plus.type="button";plus.addEventListener("click",()=>add({}));sec.append(plus);$("inputs").append(sec);inputs.set(group.key,refs);
  }
 }
 function val(e) {if(e.type!=="number")return e.value; if(!e.value.trim()||!Number.isFinite(Number(e.value)))throw Error("Enter a valid number in "+e.getAttribute("aria-label"));return Number(e.value);}
 function scenario(){
  const result={}; for(const [k,e] of Object.entries(inputs.get("params")))result[k]=val(e);
  for(const group of cfg.groups)result[group.key]=inputs.get(group.key).map(r=>Object.fromEntries(Object.entries(r).map(([k,e])=>[k,val(e)])));
  return result;
 }
 function draw(data){
  current=data;$("summary").replaceChildren();for(const [k,v] of Object.entries(data.summary)){
   const card=elem("article");card.className="metric";card.append(elem("span",k),elem("strong",v));$("summary").append(card);
  }
  let h=elem("thead"),hr=elem("tr");data.columns.forEach(c=>hr.append(elem("th",c)));h.append(hr);
  let b=elem("tbody");for(const row of data.rows){let tr=elem("tr");row.forEach(v=>tr.append(elem("td",v)));b.append(tr);}
  $("result-table").replaceChildren(h,b);$("note").textContent=data.note;$("status").textContent=data.rows.length+" computed rows";$("download").disabled=false;
 }
 function clear(message){current=null;$("summary").replaceChildren();$("result-table").replaceChildren();$("note").textContent="";$("download").disabled=true;$("status").textContent=message;}
 async function run(){
  const seq=++request; $("error").textContent="";clear("Computing…");
  try{
   const r=await fetch("/ops/api/"+main.dataset.slug,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(scenario())});
   const j=await r.json();if(seq!==request)return;if(!r.ok)throw Error(j.error||"Request failed");draw(j);
  }catch(e){if(seq!==request)return;clear("Scenario not computed.");$("error").textContent=e.message||"Unable to compute.";}
 }
 $("run").addEventListener("click",run); $("reset").addEventListener("click",()=>{render();run()});
 function csvCell(v){let s=String(v);if(typeof v==="string"&&/^[\s\u0000-\u001f]*[=+\-@]/.test(s))s="'"+s;return '"'+s.replace(/"/g,'""')+'"';}
 $("download").addEventListener("click",()=>{if(!current)return;const csv=[current.columns,...current.rows].map(r=>r.map(csvCell).join(",")).join("\r\n");let u=URL.createObjectURL(new Blob([csv],{type:"text/csv"})),a=elem("a");a.href=u;a.download=main.dataset.slug+"-synthetic-result.csv";a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);});
 fetch("/ops/sample/"+main.dataset.slug).then(r=>{if(!r.ok)throw Error("Unable to load sample");return r.json()}).then(j=>{cfg=j;render();$("run").disabled=false;$("reset").disabled=false;run()}).catch(e=>{$("status").textContent=e.message;$("run").disabled=true;$("reset").disabled=true;});
}
