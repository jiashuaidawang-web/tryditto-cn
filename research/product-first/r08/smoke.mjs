// Node.js >=18. Run: node research/product-first/r08/smoke.mjs
import {readFileSync} from 'node:fs';
const f=JSON.parse(readFileSync(new URL('./fixtures.json',import.meta.url)));
const options=JSON.parse(readFileSync(new URL('../../tryditto-original/reports/02-all-options.json',import.meta.url))).cards;
const run=(f,options)=>{
const results=[];const test=(id,actual,expected)=>results.push({id,actual,expected,pass:JSON.stringify(actual)===JSON.stringify(expected)});
const users=Object.fromEntries(f.users.map(u=>[u.id,u]));
const age=u=>{const d=f.asOf.split("-").map(Number),b=u.answers.birthday.split("-").map(Number);return d[0]-b[0]-(d[1]<b[1]||d[1]===b[1]&&d[2]<b[2]?1:0)};
const target=(a,b)=>a.answers.expectedGender.includes("Everyone")||a.answers.expectedGender.includes(({Man:"Men",Woman:"Women",Nonbinary:"Nonbinary"})[b.answers.gender]);
function gate(a,b){if(age(a)<18||age(b)<18)return "UNDERAGE";if([a,b].some(u=>u.context.consent!=="GRANTED"||!u.context.active))return "CONSENT";if(a.context.blocked.includes(b.id)||b.context.blocked.includes(a.id))return "BLOCKED";if(!target(a,b)||!target(b,a))return "TARGET";for(const [x,y] of [[a,b],[b,a]])if(x.context.confirmedNoSmoking){if(y.context.smoking===true)return "BOUNDARY";if(y.context.smoking!==false)return "NEED_CLARIFICATION"}const x=a.answers.relationshipLooking.filter(g=>g!=="Not sure yet"),y=b.answers.relationshipLooking.filter(g=>g!=="Not sure yet");if(!x.length||!y.length)return "NEED_CLARIFICATION";if(!x.some(g=>y.includes(g)))return "INTENT_MISMATCH";return "ELIGIBLE"}
for(const u of f.users){const bad=[];for(const [k,v] of Object.entries(u.answers))if(Array.isArray(options[k])&&(Array.isArray(v)?v:[v]).some(x=>!options[k].includes(x)))bad.push(k);test("options:"+u.id,bad,[])}
for(const [a,b,e] of f.expectedPairs){test("gate:"+a+b,gate(users[a],users[b]),e);test("swap:"+b+a,gate(users[b],users[a]),e)}
const [a,b,e]=f.ageSoftCase;const ar=users[b].answers.expectedAgeRange;test("age-soft",age(users[a])>=ar[0]&&age(users[a])<=ar[1]?"SUPPORTED":"CONFLICT",e);test("age-not-hard",gate(users[a],users[b]),"ELIGIBLE");
function bounds(s,c,u){const t=s+c+u;return t?[(s+c)/t,s/t,(s+u)/t]:null}
test("bounds-A",bounds(6,1,3),[.7,.6,.9]);test("bounds-B",bounds(8,1,1),[.9,.8,.9]);test("no-applicable",bounds(0,0,0),null);test("all-unknown",bounds(0,0,4),[0,0,1]);
const policy=(a,b,ta,tb)=>a>=ta&&b>=tb;test("bilateral-policy",policy(.6,.8,.5,.9),false);test("bilateral-policy-pass",policy(.6,.8,.5,.7),true);
function greedy(edges){let used=new Set(),sum=0;for(const [a,b,w] of [...edges].sort((x,y)=>y[2]-x[2]))if(w>0&&!used.has(a)&&!used.has(b)){used.add(a);used.add(b);sum+=w}return sum}
function exact(edges,i=0,used=new Set()){if(i===edges.length)return 0;const [a,b,w]=edges[i];const skip=exact(edges,i+1,used);return used.has(a)||used.has(b)?skip:Math.max(skip,w+exact(edges,i+1,new Set([...used,a,b])))}
test("greedy",greedy(f.graph),132);test("exact",exact(f.graph),171);test("empty",exact([["A","B",-1]]),0);
const venues=[[60,20,25],[90,35,20],[160,40,35],[180,25,50]];test("feasibility",venues.map(([p,a,b])=>p<=120&&a<=45&&b<=40),[true,true,false,false]);
function accept(state,actor,version,current,allowed){if(!allowed||version!==current||!["A","B"].includes(actor)||state.closed)return state;const accepted=[...new Set([...state.accepted,actor])];return {...state,accepted,status:accepted.length===2?"MUTUAL_ACCEPTED":"PARTIAL_ACCEPTED"}}
const initial={accepted:[],status:"OFFERED",closed:false};const one=accept(initial,"A",1,1,true);test("single-accept",one.status,"PARTIAL_ACCEPTED");test("duplicate-accept",accept(one,"A",1,1,true).accepted.length,1);test("agent-accept",accept(one,"AGENT",1,1,true),one);test("stale-accept",accept(one,"B",1,2,true),one);test("revoked-accept",accept(one,"B",1,1,false),one);test("dual-accept",accept(one,"B",1,1,true).status,"MUTUAL_ACCEPTED");
function apply(p,actor,rev,consent){return p.source==="USER_REPORT"&&p.confirmed&&p.owner===actor&&p.baseRevision===rev&&consent?"APPLIED":"BLOCKED"}
const p={source:"USER_REPORT",confirmed:false,owner:"A",baseRevision:1};test("unconfirmed",apply(p,"A",1,true),"BLOCKED");test("confirmed",apply({...p,confirmed:true},"A",1,true),"APPLIED");test("other-actor",apply({...p,confirmed:true},"B",1,true),"BLOCKED");test("simulation",apply({...p,confirmed:true,source:"HYPOTHETICAL"},"A",1,true),"BLOCKED");test("stale-proposal",apply({...p,confirmed:true},"A",2,true),"BLOCKED");test("revoked-proposal",apply({...p,confirmed:true},"A",1,false),"BLOCKED");
return {suite:f.version,tests:results,passed:results.filter(x=>x.pass).length,failed:results.filter(x=>!x.pass).length};};
const result=run(f,options);console.log(JSON.stringify(result,null,2));if(result.failed)process.exitCode=1;
