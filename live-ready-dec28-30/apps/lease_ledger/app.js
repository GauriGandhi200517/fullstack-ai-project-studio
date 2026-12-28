const $=id=>document.getElementById(id);
const initial=$("data").value, defaultSetting=$("setting").value;
let last=null;
const el=(tag,text,cls)=>{let node=document.createElement(tag);node.textContent=text;if(cls)node.className=cls;return node};
function render(result){
  $("metrics").replaceChildren();$("thead").replaceChildren();$("tbody").replaceChildren();
  for(const [name,value] of result.metrics){const tile=el("div","","metric");tile.append(el("span",name),el("strong",String(value)));$("metrics").append(tile);}
  const h=el("tr","");for(const col of result.columns)h.append(el("th",col));$("thead").append(h);
  for(const vals of result.rows){const row=el("tr","");for(const item of vals)row.append(el("td",String(item)));$("tbody").append(row);}
  $("note").textContent=result.note;$("export").disabled=false;
}
async function analyze(){
  $("message").textContent="Analyzing…";$("run").disabled=true;
  try{
    const res=await fetch("./api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({data:$("data").value,setting:$("setting").value})});
    const result=await res.json();if(!res.ok)throw Error(result.error||"Analysis failed.");
    last=result;render(result);$("message").textContent="Analysis complete.";
  }catch(e){$("message").textContent=e.message;last=null;$("export").disabled=true;$("metrics").replaceChildren();$("thead").replaceChildren();$("tbody").replaceChildren();$("note").textContent="";}
  finally{$("run").disabled=false;}
}
$("form").addEventListener("submit",e=>{e.preventDefault();analyze()});
$("sample").addEventListener("click",()=>{$("data").value=initial;$("setting").value=defaultSetting;analyze()});
$("export").addEventListener("click",()=>{if(!last)return;const blob=new Blob([JSON.stringify(last,null,2)],{type:"application/json"});const url=URL.createObjectURL(blob);const a=el("a","");a.href=url;a.download="analysis.json";a.click();URL.revokeObjectURL(url);});
analyze();
