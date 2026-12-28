function readForm(){return {width:n('width'),height:n('height'),gap:n('gap'),pieces:rows('pieces').map(r=>{if(r.length!==5||!['yes','no'].includes(r[4].toLowerCase()))throw Error('Use ID,width,height,quantity,yes/no');return [r[0],r[1]===''?null:Number(r[1]),r[2]===''?null:Number(r[2]),r[3]===''?null:Number(r[3]),r[4].toLowerCase()==='yes']})};}
function render(d){
  metrics(result,[['Packed',d.packed+' / '+d.total],['Unplaced',d.unplaced_count],['Occupied area',d.occupancy_percent+'%'],['Shelves',d.shelves]]);
  result.appendChild(el('p','One sheet · '+d.sheet_width+' × '+d.sheet_height+' units · minimum gap '+d.gap));
  result.appendChild(el('h3','Placement map'));
  const w=600,h=350,pad=22,scale=Math.min((w-pad*2)/d.sheet_width,(h-pad*2)/d.sheet_height),x0=(w-d.sheet_width*scale)/2,y0=(h-d.sheet_height*scale)/2;
  const svg=chart(result,'Sheet with non-overlapping placed rectangular components',w,h);
  svg.appendChild(svgEl('rect',{x:x0,y:y0,width:d.sheet_width*scale,height:d.sheet_height*scale,rx:2,fill:'#f3f0f8',stroke:'#4f3089','stroke-width':2}));
  const colors=['#7957b7','#308b86','#c07834','#b64c77','#315e9d','#7a8730','#a95a2c'],map={};let k=0;
  for(const p of d.placed){
    if(!Object.hasOwn(map,p.type))Object.defineProperty(map,p.type,{value:colors[k++%colors.length],enumerable:true});
    const x=x0+p.x*scale,y=y0+p.y*scale,ww=p.w*scale,hh=p.h*scale;
    svg.appendChild(svgEl('rect',{x,y,width:ww,height:hh,fill:map[p.type],stroke:'white','stroke-width':.7,rx:1}));
    if(ww>25&&hh>17)svgText(svg,x+3,y+13,p.id,{fill:'white','font-size':Math.min(11,ww/(p.id.length*.62))});
  }
  table(result,['Component','X','Y','W','H','Rotation'],d.placed.map(p=>[p.id,p.x,p.y,p.w,p.h,p.rotated?'90°':'None']));
  if(d.unplaced.length){result.appendChild(el('h3','Unplaced pieces'));table(result,['ID','Width','Height'],d.unplaced.map(p=>[p.id,p.w,p.h]));}
}
