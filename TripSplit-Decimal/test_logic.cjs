'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'index.html'),'utf8');
const core=html.split('<script>\n')[1].split('function save(){')[0];
const api=new Function(core+'\nreturn {Decimal,D,sum,split,converted,parseAmount,parseRate,balances,settlements,exact,validatePayment,validateExpense,fresh};')();
const {D,sum,split,converted,parseAmount,parseRate,balances,settlements,exact,validatePayment,validateExpense,fresh}=api;
let checks=[];function test(label,fn){fn();checks.push(label);}
const eq=(x,y)=>assert.equal(D(x).cmp(y),0),throws=fn=>assert.throws(fn);
const make=(vals)=>vals.map((net,i)=>({id:'P'+(i+1),net:D(net)}));
function validatePlan(b,t){const residual=new Map(b.map(x=>[x.id,D(x.net)]));for(const x of t){assert(D(x.amount).cmp('0')>0);assert(residual.get(x.from).cmp('0')<0);assert(residual.get(x.to).cmp('0')>0);residual.set(x.from,residual.get(x.from).add(x.amount));residual.set(x.to,residual.get(x.to).sub(x.amount));}for(const r of residual.values())assert(r.isZero());}
// Independent brute force: explore all possible debtor/creditor pair choices, memoize sorted integer balances.
function brute(vals,memo=new Map()){const a=vals.filter(x=>x!==0n).sort((x,y)=>x<y?-1:x>y?1:0);if(!a.length)return 0;const k=a.join(',');if(memo.has(k))return memo.get(k);let best=Infinity;for(let i=0;i<a.length&&a[i]<0n;i++)for(let j=a.length-1;j>=0&&a[j]>0n;j--){const b=a.slice(),m=-b[i]<b[j]?-b[i]:b[j];b[i]+=m;b[j]-=m;best=Math.min(best,1+brute(b,memo));}memo.set(k,best);return best;}
test('Decimal addition is exact',()=>eq(D('0.1').add('0.2'),'0.3'));
test('Decimal multiplication is exact',()=>eq(D('10.01').mul('90.125'),'902.15125'));
test('Half-up conversion at midpoint',()=>assert.equal(converted('1.00','1.005'),'1.01'));
test('Below midpoint conversion',()=>assert.equal(converted('1.00','1.00499999'),'1.00'));
test('Two decimal output',()=>assert.equal(parseAmount('1'),'1.00'));
test('Negative expense rejected',()=>throws(()=>parseAmount('-1')));
test('Sub-paisa expense rejected',()=>throws(()=>parseAmount('1.001')));
test('JPY fractional rejected',()=>throws(()=>parseAmount('1.50','JPY')));
test('Zero rate rejected',()=>throws(()=>parseRate('0')));
test('Excessive rate precision rejected',()=>throws(()=>parseRate('0.123456789')));
test('Equal split with deterministic paisa tie',()=>assert.deepEqual(split('100.00',['P3','P1','P2']).map(x=>x.share),['33.34','33.33','33.33']));
test('Weighted split exact',()=>assert.deepEqual(split('1000.01',['P1','P2','P3'],'weights',{P1:'2',P2:'1',P3:'1'}).map(x=>x.share),['500.01','250.00','250.00']));
test('Percentage split exact',()=>assert.deepEqual(split('100.01',['P1','P2'],'percent',{P1:'70',P2:'30'}).map(x=>x.share),['70.01','30.00']));
test('Percentages must total 100',()=>throws(()=>split('10',['P1','P2'],'percent',{P1:'50',P2:'49.99'})));
test('Zero weight rejected',()=>throws(()=>split('10',['P1'],'weights',{P1:'0'})));
test('No beneficiaries rejected',()=>throws(()=>split('10',[])));
test('Duplicate beneficiary rejected',()=>throws(()=>split('10',['P1','P1'])));
test('Zero amount produces zero shares',()=>assert.deepEqual(split('0',['P1','P2']).map(x=>x.share),['0.00','0.00']));
test('Single paisa conserved',()=>assert.deepEqual(split('0.01',['P2','P1','P3']).map(x=>x.share),['0.01','0.00','0.00']));
const s={...fresh(),people:[{id:'P1',name:'A'},{id:'P2',name:'B'},{id:'P3',name:'C'}],expenses:[{id:'E1',title:'Hotel',original:'10.01',currency:'EUR',rate:'90.125',amount:'902.15',payer:'P1',beneficiaries:['P2','P3'],category:'Accommodation',date:'2025-01-01'}]};
test('FX expense validates',()=>validateExpense(s.expenses[0],{...s,expenses:[]}));
test('Payer excluded from share',()=>eq(balances(s)[0].share,'0'));
test('Duplicate ID blocked',()=>throws(()=>validateExpense({...s.expenses[0],id:'e1'},s)));
test('Zero-sum expense ledger',()=>eq(sum(balances(s).map(x=>x.net)),'0'));
test('Partial payment validation',()=>validatePayment({from:'P2',to:'P1',amount:'0.01',date:'2025-01-02'},s));
test('Overpayment blocked',()=>throws(()=>validatePayment({from:'P2',to:'P1',amount:'999',date:'2025-01-02'},s)));
test('Partial payment zero-sum and residual',()=>{const p={...s,payments:[{from:'P2',to:'P1',amount:'0.01',date:'2025-01-02'}]},b=balances(p);eq(sum(b.map(x=>x.net)),0);eq(b[1].net.sub(balances(s)[1].net),'0.01');validatePlan(b,exact(b));});
test('Greedy gap example 4 vs 3',()=>{const b=make(['10','8','-8','-5','-5']);assert.equal(settlements(b).length,4);assert.equal(exact(b).length,3);validatePlan(b,exact(b));});
test('Empty balances return empty plans',()=>assert.deepEqual(exact(make(['0','0'])),[]));
test('Exact search skips above 10 nonzero',()=>assert.equal(exact(make([...Array(11).fill('1'),'-11'])),null));
test('Exact search accepts 10 nonzero',()=>assert.equal(exact(make(['1','1','1','1','1','-1','-1','-1','-1','-1'])).length,5));
let seed=7321;function rand(n){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;}
const cents=n=>new api.Decimal(BigInt(n),2).toString();
test('1,500 generated FX / weighted trip ledgers and partial payments reconcile',()=>{for(let k=0;k<1500;k++){const n=2+rand(7),ids=Array.from({length:n},(_,i)=>'P'+(i+1)),trip={...fresh(),people:ids.map(id=>({id,name:id}))};for(let i=0;i<1+rand(8);i++){const original=cents(rand(100000)),rate=cents(1+rand(20000)),amount=converted(original,rate),beneficiaries=ids.filter(()=>rand(3)!==0);if(!beneficiaries.length)beneficiaries.push(ids[0]);const weights=Object.fromEntries(beneficiaries.map(id=>[id,cents(1+rand(1000))]));const e={id:'E'+i,original,rate,amount,currency:'USD',payer:ids[rand(n)],beneficiaries,splitMode:'weights',shareValues:weights};trip.expenses.push(e);eq(sum(split(amount,beneficiaries,'weights',weights).map(x=>x.share)),amount);}let b=balances(trip);eq(sum(b.map(x=>x.net)),0);const g=settlements(b),o=exact(b);validatePlan(b,g);validatePlan(b,o);assert(o.length<=g.length);assert(g.length<=Math.max(0,b.filter(x=>!x.net.isZero()).length-1));if(g.length){const t=g[0],amount=new api.Decimal(D(t.amount).round(2).c/2n,2);if(!amount.isZero()){trip.payments.push({...t,amount:amount.toString()});b=balances(trip);eq(sum(b.map(x=>x.net)),0);validatePlan(b,exact(b));}}}});
test('250 exact results agree with independent exhaustive pair search',()=>{for(let k=0;k<250;k++){const n=2+rand(6),vals=Array.from({length:n-1},()=>BigInt(rand(21)-10));vals.push(-vals.reduce((a,b)=>a+b,0n));const b=make(vals.map(x=>new api.Decimal(x,2).toString()));assert.equal(exact(b).length,brute(vals));}});
console.log(`${checks.length} logic checks passed (1,500 generated ledgers + 250 independent exact comparisons).`);checks.forEach((x,i)=>console.log(`${i+1}. PASS ${x}`));
