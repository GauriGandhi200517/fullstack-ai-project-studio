'use strict';
const appName="ReadabilityForge";const sample={"text": "A clear report tells readers what happened. Start with the result, then describe the evidence behind it.\n\nThe project coordination committee is undertaking an extensive review of administrative procedures in order to identify potential opportunities for effective organizational communication and operational improvement.\n\nUse examples. Keep the audience in mind.", "limit": 22};
function readForm(){return {text:byId('text').value,limit:n('limit')};}
function render(d){
  metrics(result,[['Words',d.words],['Avg words / sentence',d.avg_words],['Reading ease (est.)',d.reading_ease],['Long sentences',d.long_sentences],['Grade estimate',d.grade_estimate]]);
  result.appendChild(el('p',d.sentences+' estimated sentences · '+d.paragraphs+' paragraphs · '+d.estimated_syllables+' estimated syllables.'));
  result.appendChild(el('h3','Sentence-level review'));
  d.details.forEach((p,i)=>{const card=el('article','','sentence'+(p.flagged?' flag':''));append(card,el('small','Sentence '+(i+1)+' — '+p.words+' words'+(p.flagged?' · Review length':'')),el('p',p.sentence));result.appendChild(card);});
  result.appendChild(el('h3','Common content terms'));const chips=el('div','','chips');for(const t of d.terms)chips.appendChild(el('span',t.term+' × '+t.count,'chip'));result.appendChild(chips);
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
