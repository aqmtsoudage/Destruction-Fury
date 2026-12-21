// Test du chargeur réellement utilisé par docs/index.html, sans GPU.
// node tools/test_web_vehicle_packages.js
const fs=require('node:fs/promises'), path=require('node:path'), assert=require('node:assert/strict');
const root=path.join(__dirname,'..','docs');
(async()=>{
 const html=await fs.readFile(path.join(root,'index.html'),'utf8');
 const code=html.slice(html.indexOf('function vScale('),html.indexOf('\nconst ENGB='));
 const loader=html.slice(html.indexOf('const VEHP=(()=>'),html.indexOf('\n/* names shown in game:'));
 assert(loader.includes('const VEHP='));
 const ids=JSON.parse(await fs.readFile(path.join(root,'veh/std/index.json'),'utf8')).ids;
 const run=new Function('fetch','LDT','XQ','MOB','console',code+'\nconst TYPES=Object.fromEntries('+JSON.stringify(ids)+'.map(id=>[id,{}]));const VSC=1.38;'+loader+';return VEHP;');
 for(const [xq,mob,fail] of [[false,false,false],[true,false,false],[true,true,false],[true,false,true]]){
  const requests=[],warnings=[];let outstanding=0,max=0,done=0;
  const fetch=async p=>{requests.push(p);outstanding++;max=Math.max(max,outstanding);try{const file=path.join(root,p);if(fail&&p==='veh/xq/rc.dfv.gz')return new Response(null,{status:404});return new Response(await fs.readFile(file));}finally{outstanding--}};
  const result=await run(fetch,{add:()=>()=>done++},xq,mob,{warn:(...args)=>warnings.push(args)});
  assert.deepEqual(Object.keys(result).sort(),[...ids].sort());assert.equal(done,1);assert(max<=6);
  for(const id of ids){const v=result[id];assert.equal(v.id,id);assert.equal(v.sc,1.38);assert.equal(Object.keys(v.gc).length,0);assert(v.buf.byteLength>0);}
  assert.equal(requests.length,ids.length+(fail?1:0));
  const tier=xq&&!mob?'xq':'std';assert.equal(requests.filter(p=>p.startsWith('veh/'+tier+'/')).length,ids.length);
  assert.equal(warnings.length,fail?1:0);
  console.log('OK',xq?'xHigh':'Standard',mob?'mobile':'bureau',fail?'repli Standard':'',requests.length,'requêtes, concurrence',max);
 }
})().catch(e=>{console.error(e);process.exitCode=1});
