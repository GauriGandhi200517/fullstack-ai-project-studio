
const $=id=>document.getElementById(id), out=$("results"), status=$("status");
function el(tag, text, cls){const node=document.createElement(tag); if(text!==undefined)node.textContent=String(text); if(cls)node.className=cls;return node}
function metrics(items){const box=el("div",undefined,"metrics");for(const [label,value] of items){const card=el("div",undefined,"metric");card.append(el("span",label),el("strong",value));box.append(card)}out.append(box)}
function table(headers,rows){const wrap=el("div",undefined,"tablewrap"),t=el("table"),head=el("thead"),hr=el("tr"),body=el("tbody");for(const h of headers){const x=el("th",h);x.scope="col";hr.append(x)}head.append(hr);t.append(head,body);for(const row of rows){const tr=el("tr");for(const cell of row)tr.append(el("td",cell==null?"—":cell));body.append(tr)}wrap.append(t);out.append(wrap)}
function note(text){out.append(el("p",text,"notice"))}
function section(title){out.append(el("h3",title))}
function svgNode(name, attrs, content){const n=document.createElementNS("http://www.w3.org/2000/svg",name); for(const [key,value] of Object.entries(attrs||{}))n.setAttribute(key,String(value));if(content!==undefined)n.textContent=content;return n}
function svg(viewBox,label){const n=svgNode("svg",{viewBox,role:"img","aria-label":label,class:"chart"});out.append(n);return n}
let seq=0;
async function run(e){e?.preventDefault();const marker=++seq;$("run").disabled=true;status.className="status";status.textContent="Computing on the demo backend…";try{const res=await fetch("./api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload())});const data=await res.json();if(marker!==seq)return;if(!res.ok)throw new Error(data.error||"Request failed.");out.replaceChildren();render(data);status.textContent="Computed successfully."}catch(err){if(marker!==seq)return;out.replaceChildren();status.textContent=err.message;status.className="status error"}finally{if(marker===seq)$("run").disabled=false}}


function fillSample(){$("versions").value="1.2.4\n1.3.0\n1.4.0-beta.1\n1.4.0\n2.0.0\n0.9.8";$("current").value="1.2.3";$("constraints").value="^1.2.0\n<1.4.0";$("includePrerelease").checked=false}
function payload(){return {versions:$("versions").value,current:$("current").value.trim(),constraints:$("constraints").value,includePrerelease:$("includePrerelease").checked}}
function render(r){metrics([["Recommended",r.recommended??"None"],["Release change",r.releaseChange??"—"],["Eligible",r.eligibleCount]]);section("Version precedence · highest first");table(["Version",...r.rules,"Decision"],r.rows.map(x=>[x.version,...x.checks.map(v=>v?"✓":"×"),x.eligible?"Eligible":(x.prerelease?"Review prerelease":"Excluded")]));section("Release context");out.append(el("div","Current: "+r.current,"badge"),el("div","Candidate: "+(r.recommended??"none"),"badge"));note("Build metadata does not alter precedence. The release change is based only on semantic-version components, not a guarantee of API or code compatibility. Prerelease inclusion follows the explicit checkbox.");}

$("form").addEventListener("submit",run);
$("sample").addEventListener("click",()=>{fillSample();run()});
fillSample();run();
