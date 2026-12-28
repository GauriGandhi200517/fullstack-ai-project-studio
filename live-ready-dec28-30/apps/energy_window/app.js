'use strict';
const appName="EnergyWindow";const sample={"loads": "6,1.20,0.20\n8,1.60,0.30\n11,0.80,0.10\n16,1.50,0.60\n17,2.40,0.80\n18,3.00,1.50\n19,1.20,0.50\n22,1.00,0.20", "peak_start": 16, "peak_end": 21, "peak_rate": 9.5, "off_rate": 5.2, "shift_to": 11};
function readForm(){return {loads:rows('loads').map(r=>r.map(v=>v===''?null:Number(v))),peak_start:n('peak_start'),peak_end:n('peak_end'),peak_rate:n('peak_rate'),off_rate:n('off_rate'),shift_to:n('shift_to')};}
function render(d){
  metrics(result,[['Total kWh',d.total_kwh],['Original cost',d.baseline_cost.toFixed(2)],['Shifted cost',d.scenario_cost.toFixed(2)],['Cost difference',d.difference.toFixed(2)]]);
  result.appendChild(el('p',d.moved_kwh+' kWh of assumed shiftable peak usage moved to hour '+d.target+'. Positive cost difference means lower estimated cost.'));
  result.appendChild(el('h3','24-hour baseline and scenario'));
  const svg=chart(result,'Hourly energy use, baseline green and shifted gold',600,260),max=Math.max(1,...d.hours.flatMap(h=>[h.baseline,h.scenario])),base=210;
  svg.appendChild(svgEl('rect',{x:45+d.start*22,y:25,width:(d.end-d.start)*22,height:185,fill:'#faefd4'}));
  for(let i=0;i<=4;i++){const v=max*i/4,y=base-175*i/4;svg.appendChild(svgEl('line',{x1:43,y1:y,x2:575,y2:y,stroke:'#dce2e8'}));svgText(svg,5,y+4,v.toFixed(1));}
  d.hours.forEach((h,i)=>{const px=45+i*22;svg.appendChild(svgEl('rect',{x:px,y:base-h.baseline/max*175,width:8,height:h.baseline/max*175,fill:'#176B51',rx:2}));svg.appendChild(svgEl('rect',{x:px+9,y:base-h.scenario/max*175,width:8,height:h.scenario/max*175,fill:'#b57918',rx:2}));if(i%3===0)svgText(svg,px,228,String(i));});
  svgText(svg,45,250,'Baseline',{fill:'#176B51'});svgText(svg,125,250,'Shifted',{fill:'#9b6816'});svgText(svg,200,250,'Shaded = peak window');
  table(result,['Hour','Tariff','Baseline kWh','Scenario kWh','Rate'],d.hours.filter(h=>h.baseline||h.scenario).map(h=>[h.hour,h.peak?'Peak':'Off-peak',h.baseline,h.scenario,h.rate]));
}

'use strict';
const byId=id=>document.getElementById(id), form=byId('form'), result=byId('result'), status=byId('status'), download=byId('download');
let last=null;
function el(tag,text='',cls=''){const n=document.createElement(tag); if(text!=='')n.textContent=text;if(cls)n.className=cls;return n;}
function append(parent,...nodes){for(const n of nodes)parent.appendChild(n);}
function metrics(parent,items){const box=el('div','','metrics');for(const [label,value] of items){const card=el('div','','metric');append(card,el('span',label),el('strong',String(value)));box.appendChild(card);}parent.appendChild(box);}
function table(parent,heads,rows){const wrap=el('div','','scroll'), t=el('table'),thead=el('thead'),hr=el('tr'),body=el('tbody');for(const h of heads)hr.appendChild(el('th',String(h)));thead.appendChild(hr);t.appendChild(thead);for(const row of rows){const tr=el('tr');for(const cell of row)tr.appendChild(el('td',String(cell)));body.appendChild(tr);}t.appendChild(body);wrap.appendChild(t);parent.appendChild(wrap);}
function svgEl(tag,attrs){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n;}
function svgText(svg,x,y,value,attrs={}){const t=svgEl('text',{x,y,'font-size':11,fill:'#485467',...attrs});t.textContent=String(value);svg.appendChild(t);}
function chart(parent,label,width,height){const wrap=el('div','','chart');const svg=svgEl('svg',{viewBox:'0 0 '+width+' '+height,role:'img','aria-label':label});wrap.appendChild(svg);parent.appendChild(wrap);return svg;}
function n(id){const v=byId(id).value.trim();if(!v||!Number.isFinite(Number(v)))throw Error('Enter a valid numeric value');return Number(v);}
function rows(id){return byId(id).value.trim().split(/\r?\n/).filter(x=>x.trim()).map(x=>x.split(',').map(v=>v.trim()));}
function reset(){for(const [id,v] of Object.entries(sample))byId(id).value=v;status.textContent='Synthetic sample loaded.';}
async function analyze(){let payload;
  last=null; download.disabled=true;status.className='status';status.textContent='Analyzing…';byId('analyze').disabled=true;
  try{
    payload=readForm();
    const resp=await fetch('./api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await resp.json();if(!resp.ok)throw Error(data.error||'Analysis failed');
    result.replaceChildren();render(data);last=data;download.disabled=false;status.textContent='Analysis completed using the demo backend.';
  }catch(e){result.replaceChildren(el('p','No result to display. Edit the input and retry.'));status.className='status error';status.textContent=e.message;}
  finally{byId('analyze').disabled=false;}
}
form.addEventListener('submit',e=>{e.preventDefault();analyze();});
byId('reset').addEventListener('click',()=>{reset();analyze()});
download.addEventListener('click',()=>{if(!last)return;const blob=new Blob([JSON.stringify(last,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=el('a');a.href=url;a.download=appName+'-analysis.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),500);});
reset();analyze();
