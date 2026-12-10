"use strict";
const checklistStates=["Offen","In Klärung","Erledigt"];
const checklistKey="engineering-change-agent.checklist.v1";
let checklistStore={};
let checklistPersistence=false;
try{
 const saved=JSON.parse(localStorage.getItem(checklistKey)||"{}");
 if(saved && typeof saved==="object"&&!Array.isArray(saved))checklistStore=saved;
 localStorage.setItem(checklistKey,JSON.stringify(checklistStore));
 checklistPersistence=true;
}catch{}
function checklistModel(data,result){
 if(data.kind==="traceability"){
  const evidence=d=>d.ref+"\n"+d.text;
  const proof=evidence(data.after)+"\n\n"+evidence(data.instruction);
  const items=[];
  if(result.tasks?.some(t=>t.owner==="Production"))items.push({id:"mark",owner:"Produktion",label:"Kennzeichnung mit Seriennummer und DataMatrix am Modul umstellen.",proof});
  if(result.tasks?.some(t=>t.owner==="Quality"))items.push({id:"record",owner:"Qualität",label:"Endprüfergebnis mit der Seriennummer verknüpfen.",proof});
  if(result.unknown)items.push({id:"scanner",owner:"Fertigung",label:"Klären, ob der vorhandene Scanner DataMatrix lesen kann.",proof:"Die vorliegenden Quellen enthalten keine Angaben zum Scanner.\n\n"+proof,question:true});
  if(result.status==="BLOCKED")items.push({id:"missing",owner:"Engineering",label:"Fehlende Unterlage zur Rückverfolgbarkeit anfordern.",proof:result.sources.join(" · "),question:true});
  return {change:data.before.ref+" → "+data.after.ref,summary:"Künftig braucht jedes Pumpenmodul eine eigene Seriennummer statt einer Chargennummer pro Karton.",items};
 }
 const items=[];
 const fmt=t=>Number(t).toFixed(2).replace(".",",");
 const fmtRev=d=>"Rev. "+d.revision+", ±"+fmt(d.tolerance_mm)+" mm";
 const plan=data.inspection_plan;
 if(result.status==="REVIEW")items.push({id:"plan",owner:"Qualität",label:"Prüfplan "+plan.id+" gegen Revision "+data.current.revision+" prüfen und bei Bedarf aktualisieren.",proof:"Zeichnung: "+fmtRev(data.current)+"\nPrüfplan "+plan.id+": Rev. "+plan.drawing_revision+", ±"+fmt(plan.tolerance_mm)+" mm"});
 if(result.status==="BLOCKED")items.push({id:"missing",owner:"Qualität",label:"Aktuellen Prüfplan anfordern und mit der Zeichnung abgleichen.",proof:"Keine passende Prüfplan-Unterlage vorhanden. Ohne Beleg ist keine Prüfung möglich.",question:true});
 return {change:"Zeichnung · "+data.previous.revision+" → "+data.current.revision,summary:result.status==="NO FINDING"?"Zeichnung und Prüfplan stimmen überein. Kein Prüfschritt aus diesem Vergleich.":"Zeichnung "+fmtRev(data.previous)+" → "+fmtRev(data.current)+".",items};
}
function renderChecklist(data,result,$){
 const model=checklistModel(data,result), caseKey=data.part+":"+model.change;
 const saved=Object.hasOwn(checklistStore,caseKey)?checklistStore[caseKey]:{};
 const valid=saved && typeof saved==="object"&&!Array.isArray(saved)?saved:{};
 const el=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt)x.textContent=txt;return x;};
 $("flow-change").textContent=model.change;
 $("flow-impact").textContent=[...new Set(model.items.map(item=>item.owner))].join(" · ")||"Keine Auffälligkeit";
 $("change-summary").textContent=model.summary;
 function progress(){
  const done=model.items.filter(i=>valid[i.id]==="Erledigt").length;
  const msg=model.items.length?done+" von "+model.items.length+" erledigt":"Keine offenen Prüfpunkte";
  $("check-progress").textContent=msg;$("flow-progress").textContent=msg;
  $("save-note").textContent=(checklistPersistence?"Status in diesem Browser gespeichert. ":"Status bleibt nur bis zum Neuladen erhalten. ")+"Erledigt bedeutet geprüft, nicht freigegeben.";
 }
 $("check-list").replaceChildren(...model.items.map(item=>{
  const li=el("li"), row=el("div","row-main"), body=el("div");
  body.append(el("span","owner",item.owner),el("p","task-text",item.label));
  const status=el("select");status.setAttribute("aria-label","Status: "+item.label);
  for(const name of checklistStates){const option=el("option",null,name);option.value=name;status.append(option);}
  status.value=checklistStates.includes(valid[item.id])?valid[item.id]:"Offen";
  status.addEventListener("change",()=>{
   if(!checklistStates.includes(status.value))return;
   valid[item.id]=status.value;checklistStore[caseKey]=valid;
   if(checklistPersistence){try{localStorage.setItem(checklistKey,JSON.stringify(checklistStore));}catch{checklistPersistence=false;}}
   progress();
  });
  const proof=el("details","proof");
  proof.append(el("summary",null,item.question?"Offene Frage und Beleg":"Beleg ansehen"),el("p",null,item.proof));
  row.append(body,status);li.append(row,proof);return li;
 }));
 progress();
}
