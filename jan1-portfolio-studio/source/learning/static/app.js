(() => {
  const $ = id => document.getElementById(id);
  const root=document.documentElement;
  $('theme').addEventListener('click',()=>{const dark=root.dataset.theme!=='dark';root.dataset.theme=dark?'dark':'light';$('theme').textContent=dark?'Light theme':'Dark theme';});
  const slug=root.dataset.app;
  if(!slug)return;
  let last=null, ticket=0;
  function el(tag,text){const x=document.createElement(tag);if(text!==undefined)x.textContent=String(text);return x;}
  function render(r){
    const o=$('output');o.replaceChildren();
    const cards=el('div');cards.className='metrics';
    for(const [k,v] of Object.entries(r.metrics)){const c=el('div');c.className='metric';c.append(el('small',k),el('strong',v));cards.append(c);}
    o.append(cards);
    for(const t of r.tables){
      o.append(el('h4',t.title));const wrap=el('div');wrap.className='tablewrap';const table=el('table');
      const head=el('thead');const hr=el('tr');for(const c of t.columns){const th=el('th',c);th.scope='col';hr.append(th);}head.append(hr);table.append(head);
      const body=el('tbody');for(const row of t.rows){const tr=el('tr');for(const value of row)tr.append(el('td',value));body.append(tr);}table.append(body);
      wrap.append(table);o.append(wrap);
      if(t.rows.length===0)o.append(el('p','No entries.'));
    }
    for(const n of r.notes){const p=el('p',n);p.className='note';o.append(p);}
  }
  async function load(){
    const id=++ticket;last=null;$('download').disabled=true;$('run').disabled=true;$('message').textContent='Loading sample…';
    try{const r=await fetch('/learning/sample/'+slug);if(!r.ok)throw Error('Sample unavailable');const d=await r.json();if(id!==ticket)return;$('input').value=JSON.stringify(d,null,2);await run();}
    catch(e){if(id===ticket)$('message').textContent=e.message;}
    finally{if(id===ticket)$('run').disabled=false;}
  }
  async function run(){
    const id=++ticket;last=null;$('download').disabled=true;$('run').disabled=true;$('message').textContent='Analyzing…';
    try{const d=JSON.parse($('input').value);const r=await fetch('/learning/api/'+slug,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(d)});const data=await r.json();if(id!==ticket)return;if(!r.ok)throw Error(data.error||'Request failed');
      last=data;render(data);$('download').disabled=false;$('message').textContent='Computed locally.';
    }catch(e){if(id===ticket){$('output').replaceChildren(el('p','No current result.'));$('message').textContent=e.message;}}
    finally{if(id===ticket)$('run').disabled=false;}
  }
  $('input').addEventListener('input',()=>{ticket++;last=null;$('run').disabled=false;$('download').disabled=true;$('message').textContent='Edited. Analyze to refresh.';$('output').replaceChildren(el('p','Awaiting analysis.'));});
  $('sample').addEventListener('click',load);$('run').addEventListener('click',run);
  $('download').addEventListener('click',()=>{if(!last)return;const url=URL.createObjectURL(new Blob([JSON.stringify(last,null,2)],{type:'application/json'}));const a=el('a');a.href=url;a.download=slug+'-report.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
  load();
})();
