"use strict";
const q=id=>document.getElementById(id);
const slug=document.documentElement.dataset.slug;
let model, sample, last, counter=0, busy=false;
function el(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=String(text);if(cls)n.className=cls;return n}
function pretty(key){return key.replaceAll("_"," ").replace(/^./,c=>c.toUpperCase());}
function input(parent,obj,key,prototype){
 const wrapper=el("div",undefined,"field"), label=el("label",pretty(key));const id="input-"+(++counter); label.htmlFor=id;
 const value=obj[key];
 let field;
 if(typeof prototype==="boolean"){field=el("input");field.type="checkbox";field.checked=Boolean(value);field.addEventListener("change",()=>obj[key]=field.checked);}
 else if(typeof prototype==="number"||prototype===null){
 field=el("input");field.type="number";field.step="any";field.value=value===null?"":String(value);
 if(prototype===null||key==="actual_spend"){field.placeholder="Not reported";}
 field.addEventListener("input",()=>obj[key]=field.value===""?null:Number(field.value));}
 else{field=el(typeof prototype==="string"&&prototype.length>50||["caption","copy","page_description","og_description"].includes(key)?"textarea":"input");field.value=value;field.addEventListener("input",()=>obj[key]=field.value);}
 field.id=id;wrapper.append(label,field);parent.append(wrapper);
}
function fields(){
 counter=0; q("fields").replaceChildren();const container=el("div",undefined,"fields");
 for(const [key,val] of Object.entries(model)){
 if(Array.isArray(val)){
 const block=el("section",undefined,"array"), h=el("div",undefined,"panel-heading"), add=el("button","+ Add row");
 h.append(el("h3",pretty(key)),add);block.append(h);
 add.type="button";add.disabled=val.length>=100;
 add.addEventListener("click",()=>{val.push(structuredClone(sample[key][0]));fields();});
 val.forEach((row,i)=>{const r=el("div",undefined,"row");for(const k of Object.keys(row))input(r,row,k,sample[key][0][k]);const remove=el("button","Remove row "+(i+1));remove.type="button";remove.disabled=val.length<=1;remove.addEventListener("click",()=>{val.splice(i,1);fields()});r.append(remove);block.append(r)});
 container.append(block);
 }else input(container,model,key,sample[key]);
 }
 q("fields").append(container);
}
function draw(out){
 q("summary").replaceChildren();for(const [k,v] of Object.entries(out.summary)){const d=el("div",undefined,"stat");d.append(el("span",k),el("strong",v));q("summary").append(d)}
 const table=q("report");table.replaceChildren();const head=el("thead"),tr=el("tr");out.columns.forEach(x=>{const h=el("th",x);h.scope="col";tr.append(h)});head.append(tr);table.append(head);
 const body=el("tbody");out.rows.forEach(row=>{const tr=el("tr");row.forEach(cell=>tr.append(el("td",cell===null?"—":cell)));body.append(tr)});table.append(body);
 q("notes").replaceChildren(...out.notes.map(x=>el("li",x)));last=out;q("download").disabled=false;
}
async function analyze(){
 if(busy)return;busy=true;q("analyze").disabled=true;q("reset").disabled=true;q("status").textContent="Calculating…";q("download").disabled=true;
 try{
 const res=await fetch("/design/api/"+slug,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(model)});
 const out=await res.json();if(!res.ok)throw new Error(out.error||"Request failed");
 draw(out);q("status").textContent="Calculation complete.";
 }catch(e){q("status").textContent=e.message;q("summary").replaceChildren();q("report").replaceChildren();q("notes").replaceChildren();last=null}
 finally{busy=false;q("analyze").disabled=false;q("reset").disabled=false}
}
function csvCell(x){let s=x===null?"":String(x);if(typeof x==="string"&&/^[\s]*[=+\-@\t\r\n]/.test(s))s="'"+s;return '"'+s.replaceAll('"','""')+'"'}
q("download").addEventListener("click",()=>{if(!last)return;const csv=[last.columns,...last.rows].map(row=>row.map(csvCell).join(",")).join("\r\n");const uri=URL.createObjectURL(new Blob([csv],{type:"text/csv;charset=utf-8"}));const a=el("a");a.href=uri;a.download=slug+"-report.csv";a.click();setTimeout(()=>URL.revokeObjectURL(uri),1000)});
q("theme").addEventListener("click",()=>{const dark=document.documentElement.dataset.theme!=="dark";document.documentElement.dataset.theme=dark?"dark":"light";q("theme").textContent=dark?"Light mode":"Dark mode"});
q("analyze").addEventListener("click",analyze);
q("reset").addEventListener("click",()=>{if(!sample)return;model=structuredClone(sample);fields();analyze()});
(async()=>{q("analyze").disabled=true;q("reset").disabled=true;try{const r=await fetch("/design/sample/"+slug);if(!r.ok)throw new Error("Sample unavailable");sample=await r.json();model=structuredClone(sample);fields();await analyze()}catch(e){q("status").textContent=e.message}})();
