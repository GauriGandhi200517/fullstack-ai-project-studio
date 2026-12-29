const config={"name": "LogWindow", "csv": "timestamp,count\n2026-12-29T09:00:00Z,8\n2026-12-29T09:05:00Z,10\n2026-12-29T09:10:00Z,12\n2026-12-29T09:15:00Z,9\n2026-12-29T09:20:00Z,40\n2026-12-29T09:25:00Z,8", "controls": [["bucket_minutes", "Bucket (minutes)", 5], ["baseline_buckets", "Baseline buckets", 3], ["burst_multiplier", "Burst ratio", 2], ["min_count", "Minimum burst count", 15]]};
const $=id=>document.getElementById(id);
const controls=config.controls;
function create(tag,value,cls){const e=document.createElement(tag);if(value!==undefined)e.textContent=String(value);if(cls)e.className=cls;return e}
function reset(){if(config.csv)$('csv').value=config.csv;for(const [key,label,value] of controls)$(key).value=value}
function payload(){const p={};if(config.csv)p.csv=$('csv').value;for(const [key] of controls){const raw=$(key).value;if(raw.trim()==='')throw new Error('Complete all numeric fields.');p[key]=Number(raw);if(!Number.isFinite(p[key]))throw new Error('Enter finite numbers.')}return p}
function render(d){
 $('summary').textContent=d.summary;
 $('metrics').replaceChildren();
 for(const m of d.metrics){const card=create('section',undefined,'metric');card.append(create('span',m.label),create('strong',m.value));$('metrics').append(card)}
 $('rows').replaceChildren();
 for(const row of d.rows){const tr=create('tr');for(const cell of row)tr.append(create('td',cell));$('rows').append(tr)}
 $('bars').replaceChildren();const maximum=Math.max(1,...d.bars.map(b=>b.value));
 for(const b of d.bars){const wrap=create('div',undefined,'bar-row');const label=create('span',b.label,'bar-label');const bar=create('progress');bar.max=maximum;bar.value=b.value;bar.className=b.flag?'flag':'';bar.setAttribute('aria-label',b.label+' '+b.value);wrap.append(label,bar,create('span',b.value,'bar-value'));$('bars').append(wrap)}
}
async function run(event){if(event?.preventDefault)event.preventDefault();$('run').disabled=true;$('error').textContent='';try{const res=await fetch('/api/analyze',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload())});const d=await res.json();if(!res.ok)throw new Error(d.error||'Analysis failed.');render(d);return d}catch(err){$('summary').textContent='No fresh result.';$('metrics').replaceChildren();$('rows').replaceChildren();$('bars').replaceChildren();$('error').textContent=err.message||'Retry.'}finally{$('run').disabled=false}}
$('form').addEventListener('submit',run);$('demo').addEventListener('click',()=>{reset();return run()});$('theme').addEventListener('click',()=>{let next=document.body.dataset.theme==='light'?'dark':'light';document.body.dataset.theme=next;$('theme').textContent=next==='dark'?'Light theme':'Dark theme';$('theme').setAttribute('aria-pressed',String(next==='light'))});
reset();run();
