const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm'),path=require('node:path');
const dir=path.join(__dirname,'..','docs'), d=JSON.parse(fs.readFileSync(path.join(dir,'catalog.json')));
class E{
  constructor(tag='div'){this.tag=tag;this.children=[];this.attributes={};this.value='';}
  append(...x){this.children.push(...x)}
  replaceChildren(...x){this.children=x}
  setAttribute(k,v){this.attributes[k]=v}
  focus(){}
  click(){}
  remove(){}
}
const els=Object.fromEntries('stats topics heading items search status range total scope build export result'.split(' ').map(x=>[x,new E()]));
els.status.value='all';els.range.value='recent';
const document={getElementById:i=>els[i],createElement:t=>new E(t),createElementNS:(_,t)=>new E(t),createTextNode:t=>t,body:new E()};
let captured;
class B{constructor(chunks){captured=chunks.join('')}}
class U extends URL{static createObjectURL(){return 'blob:test'} static revokeObjectURL(){}}
const program=fs.readFileSync(path.join(dir,'app.js'),'utf-8');
const promise=vm.runInNewContext(program,{document,URL:U,Blob:B,fetch:async (url)=>{assert.equal(url,'catalog.json');return {ok:true,json:async()=>d}},setTimeout:()=>0});
(async()=>{
await promise;
assert.equal(els.topics.children.length,11);
assert.equal(els.items.children.length,d.topics.reduce((n,t)=>n+t.metrics.length,0));
els.status.value='observed';els.status.onchange();
assert.equal(els.items.children.length,3);
els.search.value='实际收益率';els.search.oninput();
assert.equal(els.items.children.length,1);
const children=(node,tag)=>{if(typeof node!=='object'||!node)return [];return [...(node.tag===tag?[node]:[]),...node.children.flatMap(x=>children(x,tag))]};
assert.equal(children(els.items,'circle').length,60);
els.range.value='full';els.range.onchange();
assert.ok(children(els.items,'circle').length>=65);
els.export.onclick();
assert.ok(captured.includes('ust-10y-real')&&captured.includes('2021-01-04'));
assert.ok(!captured.includes('"ust-10y",'));
els.status.value='missing';els.status.onchange();
assert.equal(els.total.textContent,'0 项');
els.export.onclick();
assert.match(els.result.textContent,/尚无/);
els.search.value='';els.status.value='all';els.topics.children[1].onclick();
assert.equal(els.heading.textContent,'人民币汇率');
assert.equal(els.items.children.length,2);
console.log('Passed: relative asset, topic tabs, search/status, chart ranges, CSV and empty states.');
})().catch(e=>{console.error(e);process.exitCode=1});
