const test=require("node:test");
const assert=require("node:assert/strict");
const fs=require("node:fs"),vm=require("node:vm");
const core=fs.readFileSync("change-core.js","utf8");
const html=fs.readFileSync("demo.html","utf8");
function page(){
 const mk=()=>({value:"0",textContent:"",hidden:false,events:{},children:[],addEventListener(k,f){this.events[k]=f;},replaceChildren(...elements){this.children=elements;}});
 const elements=Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m=>[m[1],mk()]));
 const c=vm.createContext({document:{getElementById:id=>elements[id],createElement:mk}});
 vm.runInContext(core,c);vm.runInContext(fs.readFileSync("examples/pump-module.js","utf8"),c);vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1],c);
 return elements;
}
test("first fixture matches demo inputs",()=>{
 const fixture=JSON.parse(fs.readFileSync("examples/first_case.json")); assert.equal(require("./change-core.js").assess(fixture).status,"REVIEW");
});
test("stale plan triggers Quality review and a response never releases it",()=>{
 const e=page();assert.equal(e.status.textContent,"REVIEW");assert.match(e.detail.textContent,/IP-001.*stale.*tolerance/);
 e.queue.events.click();assert.match(e.state.textContent,/QUALITY REVIEW REQUESTED/);
 e.note.value="Quality will revise IP-001";e.record.events.click();assert.match(e.state.textContent,/RECHECK REQUIRED/);assert.equal(e.log.children.length,2);
});
test("matching case does not open a task",()=>{
 const e=page();e.case.value="1";e.case.events.change();assert.equal(e.status.textContent,"NO FINDING");assert.equal(e.queue.hidden,true);
});
test("missing inspection plan blocks and requests evidence",()=>{
 const e=page();e.case.value="2";e.case.events.change();assert.equal(e.status.textContent,"BLOCKED");e.queue.events.click();assert.match(e.state.textContent,/EVIDENCE REQUESTED/);
});
test("case actions are isolated and cannot be duplicated",()=>{
 const e=page();e.queue.events.click();e.queue.events.click();assert.equal(e.log.children.length,1);e.case.value="2";e.case.events.change();assert.equal(e.log.children.length,0);e.case.value="0";e.case.events.change();assert.equal(e.log.children.length,1);
});

test("pump module renders both tasks, evidence and scanner uncertainty",()=>{
 const e=page();e.case.value="3";e.case.events.change();
 assert.equal(e.status.textContent,"REVIEW");
 assert.match(e.before.textContent,/R-042 Rev. B/);assert.match(e.after.textContent,/DataMatrix/);assert.match(e.plan.textContent,/AA-017/);
 assert.equal(e.tasks.children.length,2);
 assert.match(e.tasks.children[0].textContent,/^Production:.*Evidence:.*R-042.*AA-017/);
 assert.match(e.tasks.children[1].textContent,/^Quality:.*Evidence:.*R-042.*AA-017/);
 assert.match(e.unknown.textContent,/do not establish/);
 e.queue.events.click();assert.match(e.state.textContent,/PRODUCTION & QUALITY REVIEW REQUESTED/);
 e.note.value="Both teams informed in this simulation";e.record.events.click();assert.match(e.state.textContent,/RECHECK REQUIRED/);
 e.case.value="0";e.case.events.change();assert.equal(e.tasks.hidden,true);assert.equal(e.unknown.hidden,true);
});
test("traceability finding is driven by differences in structured values",()=>{
 const {assess}=require("./change-core.js");
 const fixture=require("./examples/pump-module.js");
 assert.equal(assess({...fixture,instruction:null}).status,"BLOCKED");
 assert.equal(assess({...fixture,instruction:{...fixture.instruction,scope:fixture.after.scope,record:fixture.after.record}}).status,"NO FINDING");
});
