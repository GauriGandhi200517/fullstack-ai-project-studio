'use strict';
const appName="LabFit";const sample={"points": "0,0.10\n1,2.15\n2,4.12\n3,6.05\n4,8.25\n5,9.95\n6,12.30", "tolerance": 0.24, "predict": 3.5};
function readForm(){return {points:rows('points').map(r=>r.map(v=>v===''?null:Number(v))),tolerance:n('tolerance'),predict:n('predict')};}
function render(d){
  metrics(result,[['Slope',d.slope],['Intercept',d.intercept],['R²',d.r2===null?'Undefined':d.r2],['RMSE',d.rmse],['Residual flags',d.flagged]]);
  result.appendChild(el('p','Estimated y at x = '+d.predict_x+' is '+d.predicted+(d.extrapolation?' (outside sample range; extrapolation).':'.'),d.extrapolation?'note':''));
  result.appendChild(el('h3','Calibration fit'));
  const svg=chart(result,'Reference scatter with least-squares fit',600,330);
  let xmin=Math.min(...d.samples.map(p=>p.x)),xmax=Math.max(...d.samples.map(p=>p.x));
  let ymin=Math.min(...d.samples.flatMap(p=>[p.reference,p.fitted])),ymax=Math.max(...d.samples.flatMap(p=>[p.reference,p.fitted]));
  if(ymin===ymax){ymin-=.5;ymax+=.5;}const sx=x=>75+(x-xmin)/(xmax-xmin)*490, sy=y=>280-(y-ymin)/(ymax-ymin)*235;
  for(let i=0;i<=5;i++){const x=xmin+(xmax-xmin)*i/5,y=ymin+(ymax-ymin)*i/5;svg.appendChild(svgEl('line',{x1:sx(x),y1:45,x2:sx(x),y2:280,stroke:'#e4e8f0'}));svg.appendChild(svgEl('line',{x1:75,y1:sy(y),x2:565,y2:sy(y),stroke:'#e4e8f0'}));svgText(svg,sx(x)-10,299,x.toFixed(2));svgText(svg,6,sy(y)+4,y.toFixed(2));}
  const [a,b]=d.fit_line;svg.appendChild(svgEl('line',{x1:sx(a[0]),y1:sy(a[1]),x2:sx(b[0]),y2:sy(b[1]),stroke:'#3156ab','stroke-width':2.5}));
  for(const p of d.samples){
    svg.appendChild(svgEl('line',{x1:sx(p.x),x2:sx(p.x),y1:sy(p.reference),y2:sy(p.fitted),stroke:p.flagged?'#b74522':'#859ac6','stroke-dasharray':'4 3'}));
    svg.appendChild(svgEl('circle',{cx:sx(p.x),cy:sy(p.reference),r:5,fill:p.flagged?'#b74522':'#3156ab',stroke:'white','stroke-width':1}));
  }
  svgText(svg,75,320,'Dashed segments show residuals. Orange = tolerance flag.');
  table(result,['x','Reference y','Fitted','Residual','Flag'],d.samples.map(p=>[p.x,p.reference,p.fitted,p.residual,p.flagged?'Review':'Within tolerance']));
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
    const resp=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
    const data=await resp.json();if(!resp.ok)throw Error(data.error||'Analysis failed');
    result.replaceChildren();render(data);last=data;download.disabled=false;status.textContent='Analysis completed using the local backend.';
  }catch(e){result.replaceChildren(el('p','No result to display. Edit the input and retry.'));status.className='status error';status.textContent=e.message;}
  finally{byId('analyze').disabled=false;}
}
form.addEventListener('submit',e=>{e.preventDefault();analyze();});
byId('reset').addEventListener('click',()=>{reset();analyze()});
download.addEventListener('click',()=>{if(!last)return;const blob=new Blob([JSON.stringify(last,null,2)],{type:'application/json'});const url=URL.createObjectURL(blob);const a=el('a');a.href=url;a.download=appName+'-analysis.json';document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),500);});
reset();analyze();
