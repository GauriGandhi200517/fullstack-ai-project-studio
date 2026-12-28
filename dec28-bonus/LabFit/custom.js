function readForm(){return {points:rows('points').map(r=>r.map(v=>v===''?null:Number(v))),tolerance:n('tolerance'),predict:n('predict')};}
function render(d){
  metrics(result,[['Slope',d.slope],['Intercept',d.intercept],['R²',d.r2===null?'Undefined':d.r2],['RMSE',d.rmse],['Residual flags',d.flagged]]);
  result.appendChild(el('p','Estimated y at x = '+d.predict_x+' is '+d.predicted+(d.extrapolation?' (outside sample range; extrapolation).':'.'),d.extrapolation?'note':''));
  result.appendChild(el('h3','Calibration fit'));
  const svg=chart(result,'Reference scatter with least-squares fit',600,330);
  let xmin=Math.min(...d.samples.map(p=>p.x)),xmax=Math.max(...d.samples.map(p=>p.x));
  let ymin=Math.min(...d.samples.flatMap(p=>[p.reference,p.fitted])),ymax=Math.max(...d.samples.flatMap(p=>[p.reference,p.fitted]));
  if(ymin===ymax){ymin-=.5;ymax+=.5;}const sx=x=>75+(x-xmin)/(xmax-xmin)*490, sy=y=>280-(y-ymin)/(ymax-ymin)*235;
  for(let i=0;i<=5;i++){const x=xmin+(xmax-xmin)*i/5,y=ymin+(ymax-ymin)*i/5;svg.appendChild(svgEl('line',{x1:sx(x),y1:45,x2:sx(x),y2:280,stroke:'#e4e8f0'}));svg.appendChild(svgEl('line',{x1:75,y1:sy(y),x2:565,y2:sy(y),stroke:'#e4e8f0'}));svgText(svg,sx(x)-10,299,x.toFixed(2));svgText(svg,6,sy(y)+4,y.toFixed(2));}
  const [a,b]=d.fit_line;svg.appendChild(svgEl('line',{x1:sx(a[0]),y1:sy(a[1]),x2:sx(b[0]),y2:sy(b[1]),stroke:'#3156ab','stroke-width':2.5}));
  for(const p of d.samples){
    svg.appendChild(svgEl('line',{x1:sx(p.x),x2:sx(p.x),y1:sy(p.reference),y2:sy(p.fitted),stroke:p.flagged?'#b74522':'#859ac6','stroke-dasharray':'4 3'}));
    svg.appendChild(svgEl('circle',{cx:sx(p.x),cy:sy(p.reference),r:5,fill:p.flagged?'#b74522':'#3156ab',stroke:'white','stroke-width':1}));
  }
  svgText(svg,75,320,'Dashed segments show residuals. Orange = tolerance flag.');
  table(result,['x','Reference y','Fitted','Residual','Flag'],d.samples.map(p=>[p.x,p.reference,p.fitted,p.residual,p.flagged?'Review':'Within tolerance']));
}
