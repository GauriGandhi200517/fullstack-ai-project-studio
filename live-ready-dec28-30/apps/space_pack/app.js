'use strict';
const appName="SpacePack";const sample={"width": 120, "height": 80, "gap": 2, "pieces": "A,45,25,2,yes\nB,36,28,2,yes\nC,22,20,3,no\nD,65,18,1,yes\nE,18,14,2,yes"};
function readForm(){return {width:n('width'),height:n('height'),gap:n('gap'),pieces:rows('pieces').map(r=>{if(r.length!==5||!['yes','no'].includes(r[4].toLowerCase()))throw Error('Use ID,width,height,quantity,yes/no');return [r[0],r[1]===''?null:Number(r[1]),r[2]===''?null:Number(r[2]),r[3]===''?null:Number(r[3]),r[4].toLowerCase()==='yes']})};}
function render(d){
  metrics(result,[['Packed',d.packed+' / '+d.total],['Unplaced',d.unplaced_count],['Occupied area',d.occupancy_percent+'%'],['Shelves',d.shelves]]);
  result.appendChild(el('p','One sheet · '+d.sheet_width+' × '+d.sheet_height+' units · minimum gap '+d.gap));
  result.appendChild(el('h3','Placement map'));
  const w=600,h=350,pad=22,scale=Math.min((w-pad*2)/d.sheet_width,(h-pad*2)/d.sheet_height),x0=(w-d.sheet_width*scale)/2,y0=(h-d.sheet_height*scale)/2;
  const svg=chart(result,'Sheet with non-overlapping placed rectangular components',w,h);
  svg.appendChild(svgEl('rect',{x:x0,y:y0,width:d.sheet_width*scale,height:d.sheet_height*scale,rx:2,fill:'#f3f0f8',stroke:'#4f3089','stroke-width':2}));
  const colors=['#7957b7','#308b86','#c07834','#b64c77','#315e9d','#7a8730','#a95a2c'],map={};let k=0;
  for(const p of d.placed){
    if(!Object.hasOwn(map,p.type))Object.defineProperty(map,p.type,{value:colors[k++%colors.length],enumerable:true});
    const x=x0+p.x*scale,y=y0+p.y*scale,ww=p.w*scale,hh=p.h*scale;
    svg.appendChild(svgEl('rect',{x,y,width:ww,height:hh,fill:map[p.type],stroke:'white','stroke-width':.7,rx:1}));
    if(ww>25&&hh>17)svgText(svg,x+3,y+13,p.id,{fill:'white','font-size':Math.min(11,ww/(p.id.length*.62))});
  }
  table(result,['Component','X','Y','W','H','Rotation'],d.placed.map(p=>[p.id,p.x,p.y,p.w,p.h,p.rotated?'90°':'None']));
  if(d.unplaced.length){result.appendChild(el('h3','Unplaced pieces'));table(result,['ID','Width','Height'],d.unplaced.map(p=>[p.id,p.w,p.h]));}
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
