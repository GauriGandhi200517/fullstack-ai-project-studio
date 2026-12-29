'use strict';
const $=id=>document.getElementById(id);const make=(tag,text)=>{const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n};
let session,selected=null,kit=null,plan=null,verifiedSource='',selectionGeneration=0;
const stillSelected=(generation,projectSlug)=>selectionGeneration===generation&&selected?.slug===projectSlug;
function say(text,error=false){$('status').textContent=text;$('status').className='notice'+(error?' error':'')}
async function api(path,body){const opt=body===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':session.csrf},body:JSON.stringify(body)};const r=await fetch(path,opt),data=await r.json();if(!r.ok)throw Error(data.error||'Request failed');return data}
function params(){return {name:$('name').value.trim(),idea:$('idea').value.trim(),mode:$('mode').value,palette:$('palette').value}}
async function busy(button,fn){button.disabled=true;try{await fn()}catch(e){say(e.message,true)}finally{button.disabled=false}}
async function suggest(ai){if(!$('idea-form').reportValidity())return;const button=$(ai?'ai':'offline');await busy(button,async()=>{say(ai?'Asking free provider once…':'Preparing a local workflow suggestion…');const data=await api(ai?'/api/ai-plan':'/api/plan',{...params(),...(ai?{consent:$('consent').checked}:{})});$('blueprint').value=JSON.stringify(data.blueprint,null,2);$('generate').disabled=false;say(data.method+' ready. Edit this blueprint before generating.');$('consent').checked=false})}
$('idea-form').onsubmit=e=>{e.preventDefault();suggest(false)};$('ai').onclick=()=>suggest(true);
$('brief').onclick=()=>busy($('brief'),async()=>{if(!$('idea-form').reportValidity())return;const {name,idea}=params();const out=await api('/api/advanced-brief',{name,idea});const url=URL.createObjectURL(new Blob([out.brief],{type:'text/markdown'}));const a=make('a');a.href=url;a.download='advanced-app-brief.md';a.click();setTimeout(()=>URL.revokeObjectURL(url),200);say('Advanced app brief downloaded. Paste it into your preferred coding agent; Studio has not generated arbitrary code.')});
$('generate').onclick=()=>busy($('generate'),async()=>{let b;try{b=JSON.parse($('blueprint').value)}catch{throw Error('Blueprint is not valid JSON')}const generation=selectionGeneration,data=await api('/api/generate',{blueprint:b});await refresh();if(selectionGeneration===generation){const applied=await choose(data.blueprint,data.kit,data.sample_result);if(applied)say('Generated '+b.name+' successfully. Open its local app, download the source or prepare an upload.')}else say('Generated '+b.name+' successfully. Find it in the project list; your current selection is unchanged.')});
const slug=n=>n.toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'');
async function refresh(){const data=await api('/api/projects');$('project-list').replaceChildren();$('local-count').textContent=data.projects.length+' locally generated';if(!data.projects.length)$('project-list').append(make('p','No generated projects yet.'));for(const b of data.projects){const button=make('button',b.name);button.className='project';button.classList.toggle('active',selected?.slug===slug(b.name));button.onclick=()=>choose(b).catch(e=>say(e.message,true));$('project-list').append(button)}}
async function choose(b,k,result){
 const generation=++selectionGeneration,projectSlug=slug(b.name);
 // Hide all selection-bound actions until we have the kit for this exact navigation.
 selected=null;kit=null;verifiedSource='';plan=null;
 $('selected').hidden=true;$('upload').hidden=true;$('plan-details').hidden=true;$('github-link').hidden=true;$('phrase').value='';$('source-url').value='';$('live-url').value='';
 for(const btn of $('project-list').children)btn.classList.toggle('active',false);
 let nextKit;
 try{nextKit=k||await api('/api/project/'+projectSlug+'/kit')}catch(e){if(generation!==selectionGeneration)return false;throw e}
 if(generation!==selectionGeneration)return false;
 selected={b,slug:projectSlug};kit=nextKit;
$('selected').hidden=false;$('upload').hidden=false;$('selected-name').textContent=b.name;$('selected-info').textContent=b.mode+' · '+b.fields.length+' custom fields · local prototype';$('preview').href='/preview/'+selected.slug+'/';$('zip').href='/api/project/'+selected.slug+'/zip';$('source-url').value='';$('live-url').value='';$('sample').replaceChildren();
 for(const [a,v] of Object.entries(result?.metrics||{records:b.sample_rows.length})){let s=make('span',a.replaceAll('_',' ')+': '+(v??'N/A'));$('sample').append(s)}$('plan-details').hidden=true;$('github-link').hidden=true;$('phrase').value='';renderFields();for(const btn of $('project-list').children)btn.classList.toggle('active',btn.textContent===b.name);return true}
function safeLink(value,prefix){
 const v=value.trim();if(!v)return '';let u;
 try{u=new URL(v)}catch{throw Error('Enter a valid HTTPS URL')}
 const host=u.hostname.toLowerCase().replace(/\.$/,'');
 // Domain names only: reject IP literals, localhost and common private/development names.
 if(u.protocol!=='https:'||u.username||u.password||u.port||!host.includes('.')||/^[\d.]+$/.test(host)||host.includes(':')||/(^|\.)(localhost|local|internal|test|invalid|example|onion)$/.test(host)||host.endsWith('.home.arpa')||(prefix&&u.hostname!==prefix))throw Error('Only public HTTPS domain links allowed');
 if(prefix&&(u.search||u.hash))throw Error('GitHub source links cannot include query parameters or fragments');
 for(const name of u.searchParams.keys())if(/token|password|secret|signature|credential|authorization|(^|[-_])key($|[-_])|apikey|^x-amz|^x-goog|^access|^auth|^sig$/i.test(name))throw Error('Do not include access tokens or signed/private URL parameters');
 if(u.hash&&/token|password|secret|signature|credential|authorization|apikey|^#access|^#auth/i.test(u.hash))throw Error('Do not include private URL fragments');
 return u.href
}
async function copyText(text){try{await navigator.clipboard.writeText(text);say('Copied to clipboard. Nothing submitted.')}catch{const input=make('textarea',text);input.value=text;document.body.append(input);input.select();say('Clipboard unavailable. Selected text is ready to copy manually.');setTimeout(()=>input.remove(),15000)}}
function field(container,name,value){const div=make('div');div.className='field-copy';const header=make('header'),title=make('b',name),btn=make('button','Copy');btn.className='secondary';const text=Array.isArray(value)?value.join(', '):String(value||'');btn.onclick=()=>copyText(text);header.append(title,btn);div.append(header,make('p',text||'Not provided'));container.append(div)}
function renderFields(){if(!kit)return;const source=$('source-url').value.trim(),live=$('live-url').value.trim();for(const n of ['upwork','peerlist']){const c=$(n+'-fields');c.replaceChildren();for(const [k,v] of Object.entries(kit[n])){if(['source_url','live_url','status'].includes(k))continue;field(c,k.replaceAll('_',' '),v)}field(c,'source link',source);field(c,'live link',live)}}
$('links').onclick=()=>{try{const source=safeLink($('source-url').value,'github.com'),live=safeLink($('live-url').value);$('source-url').value=source;$('live-url').value=live;renderFields();say('Local draft copy updated. Manually supplied URLs are not verified by Studio.')}catch(e){say(e.message,true)}};
$('cover').onclick=()=>{if(!selected)return;const b=selected.b,coverSlug=selected.slug,c=make('canvas');c.width=1200;c.height=900;const ctx=c.getContext('2d'),colors={indigo:'#8ca7ff',teal:'#56d7c6',coral:'#ffab91',violet:'#c5a3ff'};ctx.fillStyle='#101725';ctx.fillRect(0,0,1200,900);ctx.fillStyle='#1d293b';ctx.fillRect(55,55,1090,790);ctx.fillStyle=colors[b.palette];ctx.font='bold 32px system-ui';ctx.fillText('LAUNCHFORGE  ·  PERSONAL PORTFOLIO',100,145);ctx.fillStyle='#fff';ctx.font='bold 57px system-ui';ctx.fillText(b.name,100,250,1000);ctx.fillStyle='#dce7f7';ctx.font='34px system-ui';ctx.fillText('Workflow: '+b.mode,100,350);ctx.fillText(b.fields.length+' configurable fields',100,430);ctx.fillText(b.sample_rows.length+' synthetic example records',100,510);ctx.fillStyle=colors[b.palette];ctx.font='bold 32px system-ui';ctx.fillText('AI-assisted development',100,650);ctx.fillStyle='#dce7f7';ctx.font='23px system-ui';ctx.fillText('CONCEPT COVER — NOT A BROWSER SCREENSHOT',100,760);c.toBlob(blob=>{if(!blob)return say('Cannot create PNG cover',true);const url=URL.createObjectURL(blob),link=make('a');link.href=url;link.download=coverSlug+'-concept-cover.png';link.click();setTimeout(()=>URL.revokeObjectURL(url),200)},'image/png')};
$('gh-plan').onclick=()=>busy($('gh-plan'),async()=>{
 if(!selected)throw Error('Select a project first');
 const current=selected.slug,generation=selectionGeneration;
 plan=null;$('plan-details').hidden=true;$('phrase').value='';
 let data;try{data=await api('/api/github/plan',{slug:current,branch:$('branch').value.trim()})}catch(e){if(!stillSelected(generation,current))return;throw e}
 if(!stillSelected(generation,current))return;
 plan={...data,slug:current,generation};$('plan').textContent=JSON.stringify(data.plan,null,2);$('phrase-label').firstChild.textContent='Review plan and type '+data.approval_phrase+' ';$('phrase').value='';$('plan-details').hidden=false;say('Read-only preflight ready. Verify visibility, branch and exact file manifest; no upload yet.')
});
$('gh-commit').onclick=()=>busy($('gh-commit'),async()=>{
 if(!plan||!stillSelected(plan.generation,plan.slug)||$('phrase').value!==plan.approval_phrase)throw Error('Type the exact approval phrase after reviewing source destination.');
 const current=plan,approval=$('phrase').value;
 plan=null;$('plan-details').hidden=true;$('phrase').value='';
 let data;try{data=await api('/api/github/commit',{id:current.id,approval})}catch(e){throw Error('GitHub operation for '+current.slug+': '+e.message)}
 const r=data.result;
 if(!['verified','already_verified'].includes(r.status))throw Error('Commit for '+current.slug+' not independently verified. Review GitHub before retrying.');
 const source=safeLink(r.html_url,'github.com');
 if(stillSelected(current.generation,current.slug)){
   verifiedSource=source;$('github-link').href=source;$('github-link').hidden=false;$('source-url').value=source;renderFields();
   say('GitHub source commit verified for '+current.slug+'. Upwork and Peerlist copy is ready; still not posted.')
 }else{
   say('GitHub source commit verified for '+current.slug+': '+source+'. Your current selection and its draft links are unchanged. Upwork and Peerlist still not posted.')
 }
});
$('theme').onclick=()=>{document.body.classList.toggle('light')};
(async()=>{try{session=await api('/api/session');$('known').textContent=session.known_names;$('repo').value=session.repo;$('ai-status').textContent=session.ai_key_configured?'OpenRouter key configured in environment (not displayed).':'Optional free AI: set OPENROUTER_API_KEY privately in your terminal first.';$('github-status').textContent=session.github_adapter_available?(session.github_key_configured?'Fine-grained token configured in environment.':'Set GITHUB_TOKEN privately in launch terminal. No token in browser or source.'):'GitHub integration module is unavailable.';$('gh-plan').disabled=!session.github_adapter_available||!session.github_key_configured;await refresh()}catch(e){say(e.message,true)}})();
