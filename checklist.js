"use strict";
const checklistStates=["Offen","In Klärung","Erledigt"];
const checklistLabels=["Open","Under review","Complete"];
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
  if(result.tasks?.some(t=>t.owner==="Production"))items.push({id:"mark",owner:"Production",label:"Update the module label to include its serial number and Data Matrix code.",proof});
  if(result.tasks?.some(t=>t.owner==="Quality"))items.push({id:"record",owner:"Quality",label:"Link the end-of-line test result to the serial number.",proof});
  if(result.unknown)items.push({id:"scanner",owner:"Production",label:"Verify whether the existing scanner reads Data Matrix codes.",proof:"The available documents do not specify the scanner's capabilities.\n\n"+proof,question:true});
  if(result.status==="BLOCKED")items.push({id:"missing",owner:"Engineering",label:"Request the missing traceability document.",proof:result.sources.join(" · "),question:true});
  return {change:data.before.ref+" → "+data.after.ref,summary:"Each pump module now needs its own serial number instead of one batch number per carton.",items};
 }
 const items=[];
 const fmt=t=>Number(t).toFixed(2).replace(".",",");
 const fmtRev=d=>"Rev. "+d.revision+", ±"+fmt(d.tolerance_mm)+" mm";
 const plan=data.inspection_plan;
 if(result.status==="REVIEW")items.push({id:"plan",owner:"Quality",label:"Check inspection plan "+plan.id+" against revision "+data.current.revision+" and update it if necessary.",proof:"Drawing: "+fmtRev(data.current)+"\nInspection plan "+plan.id+": Rev. "+plan.drawing_revision+", ±"+fmt(plan.tolerance_mm)+" mm"});
 if(result.status==="BLOCKED")items.push({id:"missing",owner:"Quality",label:"Request the current inspection plan and check it against the drawing.",proof:"No matching inspection plan is available. The review requires that document.",question:true});
 return {change:"Drawing · "+data.previous.revision+" → "+data.current.revision,summary:result.status==="NO FINDING"?"The drawing and inspection plan match. No review task follows from this comparison.":"Drawing "+fmtRev(data.previous)+" → "+fmtRev(data.current)+".",items};
}
function renderChecklist(data,result,$){
 const model=checklistModel(data,result), caseKey=data.part+":"+model.change.replace(/^Drawing · /,"Zeichnung · ");
 const saved=Object.hasOwn(checklistStore,caseKey)?checklistStore[caseKey]:{};
 const valid=saved && typeof saved==="object"&&!Array.isArray(saved)?saved:{};
 const el=(tag,cls,txt)=>{const x=document.createElement(tag);if(cls)x.className=cls;if(txt)x.textContent=txt;return x;};
 $("flow-change").textContent=model.change;
 $("flow-impact").textContent=[...new Set(model.items.map(item=>item.owner))].join(" · ")||"No finding";
 $("change-summary").textContent=model.summary;
 function progress(){
  const done=model.items.filter(i=>valid[i.id]==="Erledigt").length;
  const msg=model.items.length?done+" of "+model.items.length+" complete":"No open review items";
  $("check-progress").textContent=msg;$("flow-progress").textContent=msg;
  $("save-note").textContent=(checklistPersistence?"Status saved in this browser. ":"Status resets on reload. ")+"Complete means reviewed, not released.";
 }
 $("check-list").replaceChildren(...model.items.map(item=>{
  const li=el("li"), row=el("div","row-main"), body=el("div");
  body.append(el("span","owner",item.owner),el("p","task-text",item.label));
  const status=el("select");status.setAttribute("aria-label","Status: "+item.label);
  for(const [i,name] of checklistStates.entries()){const option=el("option",null,checklistLabels[i]);option.value=name;status.append(option);}
  status.value=checklistStates.includes(valid[item.id])?valid[item.id]:"Offen";
  status.addEventListener("change",()=>{
   if(!checklistStates.includes(status.value))return;
   valid[item.id]=status.value;checklistStore[caseKey]=valid;
   if(checklistPersistence){try{localStorage.setItem(checklistKey,JSON.stringify(checklistStore));}catch{checklistPersistence=false;}}
   progress();
  });
  const proof=el("details","proof");
  proof.append(el("summary",null,item.question?"Open question and evidence":"View evidence"),el("p",null,item.proof));
  row.append(body,status);li.append(row,proof);return li;
 }));
 progress();
}
