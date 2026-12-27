const normalize=s=>s.trim().replace(/\s+/g,' ');
export function extract(notes){
 if(typeof notes!=='string'||!notes.trim()||notes.length>18000)throw Error('Paste notes of 1–18,000 characters.');
 const nodes=[],edges=[],seen=new Map();
 const node=label=>{label=normalize(label);const key=label.toLowerCase();if(!seen.has(key)){seen.set(key,nodes.length+1);nodes.push({id:nodes.length+1,label});}return seen.get(key)};
 const pattern=/^(.{1,65}?)\s+(depends? on|is part of|is used by|connects? to|causes?|contains?|uses?|supports?|includes?|requires?|enables?|relates? to|is a)\s+(.{1,80}?)$/i;
 for(const m of notes.matchAll(/[^.!?\n]+(?:[.!?]+|$)/g)){
  const evidence=m[0].trim(), text=evidence.replace(/[.!?]+$/,'').trim(), match=text.match(pattern);
  if(!match)continue;
  const start=m.index+m[0].indexOf(evidence), end=start+evidence.length;
  const [_,a,verb,b]=match; if(nodes.length>98||edges.length>=150)break;
  const from=node(a),to=node(b);if(from===to)continue;
  edges.push({id:edges.length+1,from,to,label:verb.toLowerCase(),evidence,start,end,confirmed:false});
 }
 return {nodes,edges,method:'Rule-based subject–relation–object extraction; only supported verbs, exact source spans.'};
}
