import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
const templates = {
 LinkedIn:{hook:'Lead with the key takeaway',format:'Professional insight → supporting context → open question',cta:'Invite readers to share their perspective.'},
 Instagram:{hook:'Create a visual first frame',format:'Cover → 3 supporting slides → closing slide',cta:'Invite readers to save the post.'},
 Newsletter:{hook:'Open with a concise subject line',format:'Headline → context → key details → next step',cta:'Invite readers to reply with questions.'},
 X:{hook:'Lead with one clear detail',format:'Opening post → short supporting posts',cta:'Invite a relevant discussion.'}
};
export function makePlan(brief, platforms, tone='Clear') {
 if(typeof brief!=='string'||brief.trim().length<30||brief.length>8000) throw Error('Brief must contain 30–8000 characters.');
 if(!Array.isArray(platforms)||!platforms.length||platforms.some(p=>!Object.hasOwn(templates,p))) throw Error('Choose at least one supported platform.');
 if(!['Clear','Warm','Technical'].includes(tone)) throw Error('Unknown editorial tone.');
 const sentences=brief.trim().split(/(?<=[.!?])\s+|\n+/).map(s=>s.trim()).filter(Boolean);
 const words=s=>s.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[];
 const stop=new Set('a an the and or of in for to is are on with we our you your it as that this by from at be'.split(' '));
 const counts=new Map();
 words(brief).filter(w=>!stop.has(w)).forEach(w=>counts.set(w,(counts.get(w)||0)+1));
 const ranked=sentences.map((sentence,index)=>({sentence,index,score: words(sentence).filter(w=>!stop.has(w)).reduce((n,w)=>n+(counts.get(w)||0),0)/Math.sqrt(words(sentence).length||1)})).sort((a,b)=>b.score-a.score||a.index-b.index);
 const evidence=ranked.slice(0,3).sort((a,b)=>a.index-b.index).map(x=>({id:x.index+1,text:x.sentence}));
 return {method:'Extractive term-frequency ranking; no invented facts. Editorial prompts are suggestions.',tone,evidence,plans:[...new Set(platforms)].map(platform=>({platform,...templates[platform],draft:evidence.map(e=>e.text).join('\n\n'),evidenceIds:evidence.map(e=>e.id)}))};
}
const assets={'/':['index.html','text/html'],'/app.js':['app.js','text/javascript'],'/styles.css':['styles.css','text/css']};
export function createServer(){return http.createServer(async(req,res)=>{
 const send=(status,data,type='application/json')=>{res.writeHead(status,{'Content-Type':type+'; charset=utf-8','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'"});res.end(type==='application/json'?JSON.stringify(data):data)};
 try{
 if(req.method==='GET'&&assets[req.url]){const [file,type]=assets[req.url];return send(200,await readFile(new URL('public/'+file,import.meta.url)),type)}
 if(req.method==='POST'&&req.url==='/api/plan'){let body='';for await(const chunk of req){body+=chunk;if(body.length>40000)return send(413,{error:'Request too large.'})}const {brief,platforms,tone}=JSON.parse(body);return send(200,makePlan(brief,platforms,tone))}
 return send(404,{error:'Not found'});
 }catch(e){return send(400,{error:e instanceof SyntaxError?'Invalid JSON.':e.message})}
})}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)createServer().listen(Number(process.env.PORT)||8080,process.env.HOST||'127.0.0.1',()=>console.log('BriefBloom ready'));
