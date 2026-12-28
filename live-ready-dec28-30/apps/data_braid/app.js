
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


function fillSample(){$("left").value="order,customer,item\nA01,C01,Notebook\nA02,C02,Pen\nA03,C03,Folder\nA04,,Clip";$("right").value="id,city,tier\nC01,Delhi,Standard\nC02,Pune,Premium\nC02,Mumbai,Trial\nC04,Jaipur,Standard";$("leftKey").value="customer";$("rightKey").value="id";$("mode").value="left"}
function payload(){return {left:$("left").value,right:$("right").value,leftKey:$("leftKey").value.trim(),rightKey:$("rightKey").value.trim(),mode:$("mode").value}}
function render(r){metrics([["Left rows",r.leftRows],["Right rows",r.rightRows],["Output rows",r.outputRows]]);section("Join cardinality");const diagram=svg("0 0 380 125","Row counts: left, right, output");const m=Math.max(r.leftRows,r.rightRows,r.outputRows,1);[["Left",r.leftRows,"#33594f"],["Right",r.rightRows,"#a85b35"],["Output",r.outputRows,"#a3a85b"]].forEach(([label,n,color],i)=>{const y=12+i*36;diagram.append(svgNode("text",{x:14,y:y+16,fill:"#21392f","font-size":12},label));diagram.append(svgNode("rect",{x:92,y,width:Math.max(0,n/m*220),height:22,fill:color,rx:2}));diagram.append(svgNode("text",{x:325,y:y+16,fill:"#21392f","font-size":12},n));});
section("Join output");table(r.headers,r.rows);section("Data-quality signals");table(["Signal","Detail"],[["Unmatched left data row numbers",r.unmatchedLeft.join(", ")||"None"],["Unmatched right data row numbers",r.unmatchedRight.join(", ")||"None"],["Duplicate right keys",r.duplicateRightKeys.join(", ")||"None"],["Extra rows from expanded matches",r.extraRowsFromDuplicates]]);
note("Inputs and results are plain text, handled in memory; this is a bounded join preview, not a database engine.");}

$("form").addEventListener("submit",run);
$("sample").addEventListener("click",()=>{fillSample();run()});
fillSample();run();
