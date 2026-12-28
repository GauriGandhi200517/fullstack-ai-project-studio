function readForm(){
 const choices=byId('choices').value.split(/\r?\n/).map(x=>x.trim()).filter(Boolean);
 const ballots=rows('ballots').map(r=>{if(r.length!==2||r[0]==='')throw Error('Use weight,choice1>choice2');return {weight:Number(r[0]),ranking:r[1].split('>').map(x=>x.trim())};});
 return {choices,ballots};
}
function render(d){
 metrics(result,[['Total weight',d.total_weight],['Rounds',d.round_count],['Outcome',d.winner||'Unresolved']]);
 result.appendChild(el('p',d.outcome==='strict majority'?'Strict majority for '+d.winner:d.outcome+'. No winner is assigned.','note'));
 result.appendChild(el('h3','Round-by-round count'));
 for(const r of d.rounds){
    const card=el('section','','round');append(card,el('h3','Round '+r.number),el('p','Active weight '+r.active_weight+' · exhausted '+r.exhausted+' · majority ≥ '+r.majority_required));
    const bars=el('div','','bars');
    for(const [choice,count] of Object.entries(r.counts)){
      const line=el('div','','barline'), track=el('div','','bartrack'),bar=el('span');bar.style.width=(100*count/Math.max(1,r.active_weight))+'%';
      append(track,bar);append(line,el('span',choice),track,el('strong',String(count)));bars.appendChild(line);
    }
    card.appendChild(bars);
    if(r.eliminated)card.appendChild(el('p','Eliminated: '+r.eliminated));if(r.tie.length)card.appendChild(el('p','Tie at lowest count: '+r.tie.join(', ')));
    result.appendChild(card);
 }
}
