function readForm(){return {loads:rows('loads').map(r=>r.map(v=>v===''?null:Number(v))),peak_start:n('peak_start'),peak_end:n('peak_end'),peak_rate:n('peak_rate'),off_rate:n('off_rate'),shift_to:n('shift_to')};}
function render(d){
  metrics(result,[['Total kWh',d.total_kwh],['Original cost',d.baseline_cost.toFixed(2)],['Shifted cost',d.scenario_cost.toFixed(2)],['Cost difference',d.difference.toFixed(2)]]);
  result.appendChild(el('p',d.moved_kwh+' kWh of assumed shiftable peak usage moved to hour '+d.target+'. Positive cost difference means lower estimated cost.'));
  result.appendChild(el('h3','24-hour baseline and scenario'));
  const svg=chart(result,'Hourly energy use, baseline green and shifted gold',600,260),max=Math.max(1,...d.hours.flatMap(h=>[h.baseline,h.scenario])),base=210;
  svg.appendChild(svgEl('rect',{x:45+d.start*22,y:25,width:(d.end-d.start)*22,height:185,fill:'#faefd4'}));
  for(let i=0;i<=4;i++){const v=max*i/4,y=base-175*i/4;svg.appendChild(svgEl('line',{x1:43,y1:y,x2:575,y2:y,stroke:'#dce2e8'}));svgText(svg,5,y+4,v.toFixed(1));}
  d.hours.forEach((h,i)=>{const px=45+i*22;svg.appendChild(svgEl('rect',{x:px,y:base-h.baseline/max*175,width:8,height:h.baseline/max*175,fill:'#176B51',rx:2}));svg.appendChild(svgEl('rect',{x:px+9,y:base-h.scenario/max*175,width:8,height:h.scenario/max*175,fill:'#b57918',rx:2}));if(i%3===0)svgText(svg,px,228,String(i));});
  svgText(svg,45,250,'Baseline',{fill:'#176B51'});svgText(svg,125,250,'Shifted',{fill:'#9b6816'});svgText(svg,200,250,'Shaded = peak window');
  table(result,['Hour','Tariff','Baseline kWh','Scenario kWh','Rate'],d.hours.filter(h=>h.baseline||h.scenario).map(h=>[h.hour,h.peak?'Peak':'Off-peak',h.baseline,h.scenario,h.rate]));
}
