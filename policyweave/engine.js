export function clauses(s) {
  return (s.match(/[^.!?\n]+(?:[.!?]+|$)/g)||[]).map(x=>x.trim()).filter(Boolean);
}
export function similarity(a,b){
  const tokenize=s=>new Set(s.toLowerCase().match(/[\p{L}\p{N}]+/gu)||[]);
  const A=tokenize(a), B=tokenize(b), union=new Set([...A,...B]);
  return union.size?[...A].filter(t=>B.has(t)).length/union.size:0;
}
export function compare(before,after) {
 if(typeof before!=='string'||typeof after!=='string'||!before.trim()||!after.trim()||before.length>24000||after.length>24000)throw Error('Enter both versions, at most 24,000 characters each.');
 const old=clauses(before), newer=clauses(after);
 if(old.length>160||newer.length>160)throw Error('Maximum 160 clauses per version.');
 const used=new Set(); const rows=[];
 // Exact matches first, including moved clauses. Then globally rank lexical matches.
 for(let i=0;i<old.length;i++){
  const j=newer.findIndex((x,k)=>!used.has(k)&&x===old[i]);
  if(j>=0){used.add(j);rows.push({oldIndex:i,newIndex:j,status:'unchanged',before:old[i],after:newer[j],similarity:1});}
 }
 const matched=new Set(rows.map(r=>r.oldIndex));
 const candidates=[];
 for(let i=0;i<old.length;i++)if(!matched.has(i))for(let j=0;j<newer.length;j++)if(!used.has(j)){const score=similarity(old[i],newer[j]);if(score>=.35)candidates.push({i,j,score});}
 candidates.sort((a,b)=>b.score-a.score||a.i-b.i||a.j-b.j);
 for(const {i,j,score} of candidates)if(!matched.has(i)&&!used.has(j)){matched.add(i);used.add(j);rows.push({oldIndex:i,newIndex:j,status:'changed',before:old[i],after:newer[j],similarity:Math.round(score*100)/100});}
 for(let i=0;i<old.length;i++)if(!matched.has(i))rows.push({oldIndex:i,newIndex:null,status:'removed',before:old[i],after:'',similarity:0});
 for(let j=0;j<newer.length;j++)if(!used.has(j))rows.push({oldIndex:null,newIndex:j,status:'added',before:'',after:newer[j],similarity:0});
 return rows.sort((a,b)=>(a.oldIndex??Infinity)-(b.oldIndex??Infinity)||a.newIndex-b.newIndex).map((r,i)=>({...r,id:i+1,note:''}));
}
