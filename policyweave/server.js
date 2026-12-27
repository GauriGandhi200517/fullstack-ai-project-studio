import http from 'node:http';
import {readFile} from 'node:fs/promises';
import {compare} from './engine.js';
const assets={'/':['index.html','text/html'],'/style.css':['style.css','text/css'],'/app.js':['app.js','text/javascript']};
export function createServer(){
 return http.createServer(async(req,res)=>{
  const respond=(status,obj)=>{res.writeHead(status,{'Content-Type':'application/json','Cache-Control':'no-store'});res.end(JSON.stringify(obj));};
  try {
   const pathname=new URL(req.url,'http://localhost').pathname;
   if(pathname==='/api/compare'&&req.method==='POST'){
    let body=''; for await(const chunk of req){body+=chunk;if(body.length>100000)return respond(413,{error:'Request too large'});}
    const {before,after}=JSON.parse(body);
    return respond(200,{rows:compare(before,after),method:'Exact matching then greedy Jaccard token similarity (≥ 0.35).'});
   }
   if(req.method==='GET'&&assets[pathname]){
    const [file,type]=assets[pathname];res.writeHead(200,{'Content-Type':type,'X-Content-Type-Options':'nosniff','Content-Security-Policy':"default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; frame-ancestors 'none'"});return res.end(await readFile(new URL(file,import.meta.url)));
   }
   respond(404,{error:'Not found'});
  }catch(err){respond(400,{error:err.message});}
 });
}
if(process.argv[1]&&import.meta.url===new URL('file://'+process.argv[1]).href)createServer().listen(process.env.PORT||8080,process.env.HOST||'127.0.0.1',()=>console.log('PolicyWeave ready'));
