import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {pathToFileURL} from 'node:url';
export function buildTimeline(script,wpm) {
 if(typeof script!=='string'||script.trim().length<3||script.length>6000)throw Error('Enter an original script of 3–6000 characters.');
 if(!Number.isFinite(wpm)||wpm<90||wpm>220)throw Error('Pacing must be 90–220 words/minute.');
 const lines=script.trim().split(/\n+|(?<=[.!?])\s+/).filter(Boolean);
 const scenes=[];
 for(const line of lines){const words=line.trim().split(/\s+/);for(let i=0;i<words.length;i+=12)scenes.push({caption:words.slice(i,i+12).join(' '),visual:'',id:scenes.length+1})}
 return retime(scenes,wpm);
}
export function retime(scenes,wpm){
 if(!Number.isFinite(wpm)||wpm<90||wpm>220)throw Error('Pacing must be 90–220 words/minute.');
 if(!Array.isArray(scenes)||!scenes.length||scenes.length>250)throw Error('Timeline needs 1–250 scenes.');
 let elapsed=0;
 const timed=scenes.map((s,i)=>{
 if(!s||typeof s.caption!=='string'||!s.caption.trim()||s.caption.length>500||typeof s.visual!=='string'||s.visual.length>500)throw Error('Each scene needs a caption and optional visual note, max 500 characters each.');
 const caption=s.caption.trim().replace(/\s+/g,' '),count=caption.split(' ').length;
 const duration=Math.max(1200,Math.ceil(count*60000/wpm)),start=elapsed;elapsed+=duration;
 const cps=caption.length/(duration/1000),warnings=[];
 if(cps>17)warnings.push('Fast reading: >17 characters/sec');
 if(caption.length>84)warnings.push('Long caption: >84 characters');
 if(duration>7000)warnings.push('Long cue: consider splitting');
 return {id:i+1,caption,visual:s.visual,start,end:elapsed,duration,cps:Math.round(cps*10)/10,warnings};
 });
 return {wpm,scenes:timed,totalMs:elapsed,warningCount:timed.reduce((n,s)=>n+s.warnings.length,0)};
}
function stamp(ms){const h=Math.floor(ms/3600000),m=Math.floor(ms/60000)%60,s=Math.floor(ms/1000)%60;return [h,m,s].map(v=>String(v).padStart(2,'0')).join(':')+','+String(ms%1000).padStart(3,'0')}
export function toSrt(scenes){return scenes.map((s,i)=>[i+1,stamp(s.start)+' --> '+stamp(s.end),s.caption,''].join('\n')).join('\n')+'\n'}
const assets={'/':['index.html','text/html'],'/app.js':['app.js','text/javascript'],'/styles.css':['styles.css','text/css']};
export function createServer(){return http.createServer(async(req,res)=>{
 const send=(status,data,type='application/json')=>{res.writeHead(status,{'Content-Type':type+'; charset=utf-8','X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'"});res.end(type==='application/json'?JSON.stringify(data):data)};
 try{if(req.method==='GET'&&assets[req.url]){const [file,type]=assets[req.url];return send(200,await readFile(new URL('public/'+file,import.meta.url)),type)}
 if(req.method==='POST'&&['/api/build','/api/retime','/api/srt'].includes(req.url)){let raw='';for await(const chunk of req){raw+=chunk;if(raw.length>300000)return send(413,{error:'Request too large.'})}const {script,scenes,wpm}=JSON.parse(raw);const result=req.url==='/api/build'?buildTimeline(script,wpm):retime(scenes,wpm);return send(200,req.url==='/api/srt'?toSrt(result.scenes):result,req.url==='/api/srt'?'text/plain':'application/json')}
 return send(404,{error:'Not found'});}catch(e){return send(400,{error:e instanceof SyntaxError?'Invalid JSON.':e.message})}
})}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href)createServer().listen(Number(process.env.PORT)||8081,process.env.HOST||'127.0.0.1',()=>console.log('ClipCanvas ready'));
