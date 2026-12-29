const config={"name": "LicenseLedger", "fields": [{"key": "packages", "label": "Package metadata (JSON)", "format": "json", "sample": "[\n  {\n    \"name\": \"web-kit\",\n    \"version\": \"1.4.0\",\n    \"license\": \"MIT\"\n  },\n  {\n    \"name\": \"csv-utils\",\n    \"version\": \"2.1.0\",\n    \"license\": \"Apache 2.0\"\n  },\n  {\n    \"name\": \"theme-engine\",\n    \"version\": \"0.8.2\",\n    \"license\": \"MIT OR BSD-3-Clause\"\n  },\n  {\n    \"name\": \"legacy-helper\",\n    \"version\": \"0.9.0\",\n    \"license\": null\n  },\n  {\n    \"name\": \"tiny-sort\",\n    \"version\": \"1.2\",\n    \"license\": \"BSD-3-Clause\"\n  }\n]", "type": "textarea"}]};
const $=x=>document.getElementById(x);
const fields=config.fields;
function seed(){for(const f of fields)$(f.key).value=f.sample; }
function text(tag,v,cl){const e=document.createElement(tag);e.textContent=String(v??"");if(cl)e.className=cl;return e}
function render(data){
  const results=$("results");results.replaceChildren();
  results.append(text("p",data.summary,"summary"));
  const metrics=text("div","","metrics");
  for(const m of data.metrics){const e=text("div","","metric");e.append(text("strong",m.value),text("span",m.label));metrics.append(e)}
  results.append(metrics);
  if(data.rows.length){const w=text("div","","table-wrap"),t=document.createElement("table"),head=document.createElement("thead"),tr=document.createElement("tr"),body=document.createElement("tbody");for(const h of data.columns)tr.append(text("th",h));head.append(tr);t.append(head);for(const row of data.rows){const rr=document.createElement("tr");for(const cell of row)rr.append(text("td",cell));body.append(rr)}t.append(body);w.append(t);results.append(w)}
  else results.append(text("p","No matching detail rows.","empty"));
  window.lastResult=data;
  $("export").disabled=false;
}
async function run(e){
 e?.preventDefault();$("error").textContent="";$("run").disabled=true;$("export").disabled=true;$("results").replaceChildren(text("p","Computing…","empty"));
 try{const request={};for(const f of fields){let v=$(f.key).value;if(f.format==="number"){if(!v.trim())throw new Error(f.label+" is required");v=Number(v)}else if(f.format==="json"){try{v=JSON.parse(v)}catch{throw new Error(f.label+" must contain valid JSON")}}request[f.key]=v}
 const res=await fetch("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(request)});const data=await res.json();if(!res.ok)throw new Error(data.error||"Analysis failed");render(data)
 }catch(err){$("error").textContent=err.message;$("results").replaceChildren(text("p","Adjust your inputs and try again.","empty"))}
 finally{$("run").disabled=false}
}
$("form").addEventListener("submit",run);
$("example").addEventListener("click",()=>{seed();run()});
$("theme").addEventListener("click",()=>{const next=document.body.dataset.theme==="light"?"dark":"light";document.body.dataset.theme=next;$("theme").textContent=next==="light"?"Dark theme":"Light theme";$("theme").setAttribute("aria-pressed",String(next==="light"))});
$("export").addEventListener("click",()=>{if(!window.lastResult)return;const url=URL.createObjectURL(new Blob([JSON.stringify(window.lastResult,null,2)],{type:"application/json"}));const a=document.createElement("a");a.href=url;a.download=config.name+"-report.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
seed();run();
