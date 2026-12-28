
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


function fillSample(){$("states").value="Idle\\nReview\\nApproved\\nRejected\\nArchived\\nOrphan".replaceAll("\\n","\n");$("start").value="Idle";$("transitions").value="Idle | submit | Review\nReview | approve | Approved\nReview | reject | Rejected\nApproved | archive | Archived\nRejected | submit | Review";$("events").value="submit\napprove\narchive";}
function payload(){return {states:$("states").value,start:$("start").value.trim(),transitions:$("transitions").value,events:$("events").value}}
function render(r){metrics([["Reachable",r.reachable+"/"+r.states.length],["Trace",r.accepted?"Pass":"Stopped"],["Final state",r.final]]); section("State map · blue reachable, amber unreachable");
const cols=Math.min(4,r.states.length),rows=Math.ceil(r.states.length/cols),h=rows*92+28,w=cols*155+12; const diagram=svg("0 0 "+w+" "+h,"State nodes and connection lines, labeled by events below");const positions=new Map();r.states.forEach((s,i)=>positions.set(s.name,{x:(i%cols)*155+20,y:Math.floor(i/cols)*92+30}));
for(const [a,event,b] of r.transitions){const p=positions.get(a),q=positions.get(b);if(a!==b){diagram.append(svgNode("line",{x1:p.x+55,y1:p.y+17,x2:q.x+55,y2:q.y+17,stroke:"#899ab9","stroke-width":1.6}));}else{diagram.append(svgNode("circle",{cx:p.x+55,cy:p.y+3,r:21,stroke:"#899ab9",fill:"none"}));}}
for(const s of r.states){const p=positions.get(s.name);diagram.append(svgNode("rect",{x:p.x,y:p.y,width:126,height:40,rx:8,fill:s.reachable?"#dbe7ff":"#ffedbd",stroke:s.terminal?"#34496a":"#8895a7","stroke-width":s.terminal?2:1}));diagram.append(svgNode("text",{x:p.x+63,y:p.y+24,"text-anchor":"middle",fill:"#17223b","font-size":11},s.name.length>17?s.name.slice(0,16)+"…":s.name));if(s.name===r.initial)diagram.append(svgNode("text",{x:p.x+63,y:p.y+55,"text-anchor":"middle",fill:"#4066b0","font-size":10},"INITIAL"));}
section("Transition definitions");table(["Source","Event","Destination"],r.transitions);
section("Step-by-step trace");const trace=el("div",undefined,"timeline");for(const [i,t] of r.trace.entries()){const step=el("div",undefined,"step"+(t.accepted?"":" fail"));step.append(el("strong",(i+1)+". "+t.event),el("div",t.source+" → "+(t.destination??"Invalid transition")));trace.append(step)}out.append(trace);note(r.unreachable.length?"Unreachable from initial state: "+r.unreachable.join(", "):"Every declared state is reachable.");}

$("form").addEventListener("submit",run);
$("sample").addEventListener("click",()=>{fillSample();run()});
fillSample();run();
