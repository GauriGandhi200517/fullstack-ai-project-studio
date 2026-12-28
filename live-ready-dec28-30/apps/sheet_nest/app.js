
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


const sample={paperWidth:210,paperHeight:297,cardWidth:85,cardHeight:55,margin:10,gap:3,quantity:125};
function fillSample(){for(const [key,value]of Object.entries(sample))$(key).value=value}
function payload(){return Object.fromEntries(Object.keys(sample).map(k=>[k,Number($(k).value)]))}
function render(r){metrics([["Cards / sheet",r.best.perSheet],["Sheets needed",r.best.sheets],["Last sheet empty",r.unusedLastSheet]]);section("First-sheet preview · "+r.best.orientation);const diagram=svg("0 0 "+r.paperWidth+" "+r.paperHeight,"Scaled printable card layout");diagram.append(svgNode("rect",{x:0,y:0,width:r.paperWidth,height:r.paperHeight,fill:"#fffef8"}));diagram.append(svgNode("rect",{x:r.margin,y:r.margin,width:r.paperWidth-2*r.margin,height:r.paperHeight-2*r.margin,stroke:"#b4a783","stroke-width":.7,"stroke-dasharray":"2 2",fill:"none"}));for(const [i,v]of r.preview.entries()){diagram.append(svgNode("rect",{x:v.x,y:v.y,width:v.width,height:v.height,fill:i%2?"#d8dfc8":"#c1d2ac",stroke:"#415c36","stroke-width":.6}));if(v.width>=20&&v.height>=12)diagram.append(svgNode("text",{x:v.x+v.width/2,y:v.y+v.height/2+.8,"font-size":Math.min(4,v.height/4),"text-anchor":"middle",fill:"#415c36"},i+1));}section("Orientation comparison");table(["Orientation","Columns × rows","Cards per sheet","Sheets","Paper coverage"],r.options.map(v=>[v.orientation,v.columns+" × "+v.rows,v.perSheet,v.sheets,v.coverage+"%"]));if(r.previewTruncated)note("Preview limited to 300 rectangles; calculations include all cards.");note("Coverage is geometric card area, not ink usage. The preview is illustrative, not a print-ready file or a globally optimized packing.");}

$("form").addEventListener("submit",run);
$("sample").addEventListener("click",()=>{fillSample();run()});
fillSample();run();
