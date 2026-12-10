"use strict";
function assess(data){
 if(data.kind==="traceability") return assessTraceability(data);
 const {previous,current,inspection_plan:plan}=data;
 const valid=x=>x && typeof x.revision==="string" && x.revision.trim() && Number.isFinite(x.tolerance_mm) && x.tolerance_mm>0;
 if (!valid(previous)||!valid(current)) return {status:"BLOCKED",detail:"Drawing evidence is incomplete.",sources:["previous","current"]};
 if (!plan || !plan.id || !plan.drawing_revision || !Number.isFinite(plan.tolerance_mm) || plan.tolerance_mm<=0) return {status:"BLOCKED",detail:"Obtain the current inspection plan before proceeding.",sources:["inspection_plan"]};
 const stale=plan.drawing_revision!==current.revision, mismatch=plan.tolerance_mm!==current.tolerance_mm;
 const detail=[stale&&"drawing revision is stale",mismatch&&"tolerance differs"].filter(Boolean).join("; ");
 return {status:detail?"REVIEW":"NO FINDING",detail: detail ? plan.id+": "+detail+". Quality review required." : "Revision and tolerance match the inspection plan. This is not a release.",
 sources:["current.revision","current.tolerance_mm","inspection_plan.drawing_revision","inspection_plan.tolerance_mm"]};
}
function assessTraceability({before,after,instruction}){
 const valid=d=>d && d.ref && d.text && d.scope && d.record;
 if(![before,after,instruction].every(valid)) return {status:"BLOCKED",detail:"Traceability evidence is missing or incomplete.",sources:["R-042","AA-017"]};
 const tasks=[];
 const add=(owner,action)=>tasks.push({owner,action,evidence:after.ref+": "+after.text+" / "+instruction.ref+": "+instruction.text});
 if(after.scope!==instruction.scope) add("Production","Review how to apply the unique DataMatrix serial number to each module.");
 if(after.record!==instruction.record) add("Quality","Review how to link the end-of-line test result to the module serial number.");
 return {status:tasks.length?"REVIEW":"NO FINDING",detail:tasks.length?"Traceability changes from carton lot to individual module.":"The structured traceability fields match. This is not a release.",
 sources:[before.ref,after.ref,instruction.ref],tasks,
 unknown:tasks.length?"The excerpts do not establish whether the station can already scan DataMatrix codes.":""};
}
function transition(status,action,note,kind){
 if(!["REVIEW","BLOCKED"].includes(status)) throw Error("No open action for this result.");
 if(action==="queue"&&status==="REVIEW") return kind==="traceability" ? "PRODUCTION & QUALITY REVIEW REQUESTED (LOCAL)" : "QUALITY REVIEW REQUESTED (LOCAL)";
 if(action==="request"&&status==="BLOCKED") return "EVIDENCE REQUESTED (LOCAL)";
 if(action==="record"&&note.trim()) return "RESPONSE RECORDED · RECHECK REQUIRED";
 throw Error("No valid action.");
}
if(typeof module!=="undefined") module.exports={assess,transition};