// Mock DOM executes actual Studio/generated frontend JS against live temporary loopback server.
// It is not a real browser screenshot or layout/visual QA.
'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm');
const base=process.argv[2];
function mockDocument(){
  class Node {
    constructor(tag){this.tag=tag;this.children=[];this.value='';this.checked=false;this.disabled=false;this.hidden=false;this.dataset={};this.textContent='';this.className='';this.firstChild={textContent:''};this.classList={toggle:(k,on)=>{if(on===undefined)on=!this.className.includes(k);this.className=this.className.replace(k,'').trim()+(on?' '+k:'')},contains:k=>this.className.split(' ').includes(k)}}
    append(...items){this.children.push(...items)} replaceChildren(...items){this.children=[...items]} reportValidity(){return true}
    get elements(){return {namedItem:key=>{const walk=n=>n.name===key?n:n.children.map(walk).find(Boolean);return walk(this)}}}
    click(){return this.onclick?.()} select(){} remove(){} scrollIntoView(){}
  }
  const ids=new Map();const body=new Node('body');
  return {doc:{body,title:'',createElement:tag=>new Node(tag),getElementById:id=>{if(!ids.has(id))ids.set(id,new Node('div'));return ids.get(id)}},ids};
}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
async function until(pred,label){for(let i=0;i<150;i++){if(pred())return;await sleep(15)}throw Error('Timeout '+label)}
async function load(path,jsPath,intercept){
  const {doc,ids}=mockDocument(),location=new URL(path,base),storage={};
  const context=vm.createContext({document:doc,location,navigator:{clipboard:{writeText:async()=>{}}},localStorage:{getItem:k=>storage[k],setItem:(k,v)=>storage[k]=v},console,confirm:()=>true,URL,Blob,setTimeout,clearTimeout,fetch:(url,opt={})=>{const link=new URL(url,location),options={...opt,headers:{Origin:new URL(base).origin,...(opt.headers||{})}};return intercept?.(link,options)||fetch(link,options)}});
  vm.runInContext(await (await fetch(new URL(jsPath,location))).text(),context);
  return {doc,ids,at:id=>doc.getElementById(id)};
}
(async()=>{
  let interceptor;const root=await load('/','/app.js',(url,opt)=>interceptor?.(url,opt));
  await until(()=>root.at('known').textContent!=='','session init');
  root.at('name').value='MockDOM Studio Unique';root.at('idea').value='Calculate profit from revenue and cost';root.at('mode').value='auto';root.at('palette').value='teal';
  root.at('idea-form').onsubmit({preventDefault(){}});
  await until(()=>root.at('blueprint').value.includes('calculator'),'offline plan');
  assert.equal(JSON.parse(root.at('blueprint').value).operation.kind,'subtract');
  await root.at('generate').click();
  await until(()=>root.at('preview').href,'generated');
  assert.equal(root.at('selected-name').textContent,'MockDOM Studio Unique');assert(root.at('zip').href.endsWith('/zip'));
  assert.equal(root.at('upwork-fields').children.length>=5,true);assert(root.at('peerlist-fields').children.length>=5);
  assert(root.at('sample').children.length>=2);
  const app=await load(root.at('preview').href,'app.js');
  await until(()=>app.at('body').children.length===2,'initial generated sample');
  assert(app.at('body').children[0].children.some(td=>td.textContent==='90'));
  app.at('record').elements.namedItem('item').value='Synthetic Added';
  app.at('record').elements.namedItem('a').value='100';
  app.at('record').elements.namedItem('b').value='30';
  await app.at('save').click();
  assert.equal(app.at('body').children.length,3);assert(app.at('body').children[2].children.some(td=>td.textContent==='70'));
  app.at('body').children[2].children.at(-1).children[0].click();
  app.at('record').elements.namedItem('a').value='130';
  await app.at('save').click();
  assert(app.at('body').children[2].children.some(td=>td.textContent==='100'));
  await app.at('body').children[2].children.at(-1).children[1].click();
  assert.equal(app.at('body').children.length,2);
  app.at('theme').click();assert.equal(app.doc.body.dataset.theme,'light');
  // Generate a second real app. Then intercept only specific HTTP responses to simulate network reordering.
  root.at('name').value='MockDOM Other Project';root.at('idea').value='Track books and assignments';
  root.at('idea-form').onsubmit({preventDefault(){}});
  await until(()=>root.at('blueprint').value.includes('MockDOM Other Project'),'second plan');
  await root.at('generate').click();
  assert.equal(root.at('selected-name').textContent,'MockDOM Other Project');
  const firstSlug='mockdom-studio-unique',secondSlug='mockdom-other-project';
  const kitA=await(await fetch(base+'/api/project/'+firstSlug+'/kit')).json();
  const project=name=>root.at('project-list').children.find(x=>x.textContent===name);
  const nextResponse=data=>Promise.resolve({ok:true,json:async()=>data});
  let releaseKit;
  interceptor=(url)=>url.pathname==='/api/project/'+firstSlug+'/kit'?new Promise(resolve=>{releaseKit=()=>resolve({ok:true,json:async()=>kitA})}):null;
  const stale=project('MockDOM Studio Unique').click();
  assert.equal(root.at('upload').hidden,true);
  await project('MockDOM Other Project').click();
  releaseKit();await stale;
  assert.equal(root.at('selected-name').textContent,'MockDOM Other Project');
  assert(root.at('preview').href.includes(secondSlug));
  assert.equal(root.at('upwork-fields').children[0].children[1].textContent,'MockDOM Other Project');
  // A delayed preflight for project A must not become project B's plan.
  let releasePlan;
  const planA={id:'mock-plan',plan:{target:'generated-apps/'+firstSlug},approval_phrase:'PUBLISH '+firstSlug};
  interceptor=(url)=>url.pathname==='/api/github/plan'?new Promise(resolve=>{releasePlan=()=>resolve({ok:true,json:async()=>planA})}):null;
  await project('MockDOM Studio Unique').click();
  const stalePlan=root.at('gh-plan').click();
  await project('MockDOM Other Project').click();
  releasePlan();await stalePlan;
  assert.equal(root.at('plan-details').hidden,true);
  // A delayed approved commit for A remains verified for A alone, even if B is selected.
  let releaseCommit;
  const urlA='https://github.com/GauriGandhi200517/fullstack-ai-project-studio/tree/main/generated-apps/'+firstSlug;
  interceptor=(url)=>url.pathname==='/api/github/plan'?nextResponse(planA):
    url.pathname==='/api/github/commit'?new Promise(resolve=>{releaseCommit=()=>resolve({ok:true,json:async()=>({result:{status:'verified',html_url:urlA}})})}):null;
  await project('MockDOM Studio Unique').click();
  await root.at('gh-plan').click();
  root.at('phrase').value=planA.approval_phrase;
  const staleCommit=root.at('gh-commit').click();
  await project('MockDOM Other Project').click();
  root.at('source-url').value='https://github.com/example/other';
  releaseCommit();await staleCommit;
  assert.equal(root.at('source-url').value,'https://github.com/example/other');
  assert.equal(root.at('github-link').hidden,true);
  assert(root.at('status').textContent.includes(firstSlug));
  assert(root.at('status').textContent.includes('unchanged'));
  // Manual handoff links reject common private hosts, signed links, and source-query strings.
  for(const link of ['https://127.0.0.1/','https://192.168.1.10/','https://example.local/','https://example.com/?access_token=hidden','https://example.com/?X-Amz-Signature=hidden']){
    root.at('live-url').value=link;root.at('links').click();assert(root.at('status').className.includes('error'),link);
  }
  root.at('live-url').value='https://project.example.com/demo';
  root.at('source-url').value='https://github.com/example/other?x=1';root.at('links').click();assert(root.at('status').className.includes('error'));
  root.at('source-url').value='https://github.com/example/other';root.at('links').click();assert(!root.at('status').className.includes('error'));
  console.log('PASS manual link validation: private/literal hosts, signed URLs, and GitHub query strings rejected.');
  console.log('PASS delayed mock kit/preflight/commit responses: stale selection cannot transplant project data or verified source link.');
  console.log('PASS actual Studio HTTP + executed mock DOM: offline calculator plan, generate, project card, ZIP/draft fields, preview sample render, add/edit/remove with actual backend results, theme toggle.');
})().catch(e=>{console.error(e);process.exitCode=1});
