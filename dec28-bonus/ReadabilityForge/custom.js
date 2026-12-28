function readForm(){return {text:byId('text').value,limit:n('limit')};}
function render(d){
  metrics(result,[['Words',d.words],['Avg words / sentence',d.avg_words],['Reading ease (est.)',d.reading_ease],['Long sentences',d.long_sentences],['Grade estimate',d.grade_estimate]]);
  result.appendChild(el('p',d.sentences+' estimated sentences · '+d.paragraphs+' paragraphs · '+d.estimated_syllables+' estimated syllables.'));
  result.appendChild(el('h3','Sentence-level review'));
  d.details.forEach((p,i)=>{const card=el('article','','sentence'+(p.flagged?' flag':''));append(card,el('small','Sentence '+(i+1)+' — '+p.words+' words'+(p.flagged?' · Review length':'')),el('p',p.sentence));result.appendChild(card);});
  result.appendChild(el('h3','Common content terms'));const chips=el('div','','chips');for(const t of d.terms)chips.appendChild(el('span',t.term+' × '+t.count,'chip'));result.appendChild(chips);
}
