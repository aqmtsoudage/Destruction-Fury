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
 const run=new Function('fetch','LDT','XQ','MOB','console',code+'\nconst TYPES=Object.fromEntries('+JSON.stringify(ids)+'.map(id=>[id,{}]));const VSC=1.38;'+loader+';return VEHP;'),runAll=new Function('fetch','LDT','XQ','MOB','console','setTimeout','DecompressionStream',code+'\nconst TYPES=Object.fromEntries('+JSON.stringify(ids)+'.map(id=>[id,{}]));const VSC=1.38;'+loader+';return{VEHP,vehOk,vehNeed,gunz,get VEH(){return VEH}};');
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
 // Réseau capricieux : une voiture n'a pas de carrosserie de remplacement, son modèle doit donc finir par arriver ou être redemandé.
 const net=(cut,noDS)=>{const n={},warnings=[];let on=true;const fetch=async p=>{const id=p.match(/(\w+)\.dfv/)[1];n[p]=(n[p]||0)+1;if(on&&cut(id,n[p]))throw TypeError('Failed to fetch');return new Response(await fs.readFile(path.join(root,p)))};
  const G=runAll(fetch,{add:()=>()=>{}},false,false,{warn:(...a)=>warnings.push(a)},f=>setImmediate(f),noDS?undefined:DecompressionStream);return{G,n,warnings,back:()=>{on=false}}};
 {const t=net((id,k)=>id==='ht'&&k<3),V=await t.G.VEHP;assert.equal(V.ht.id,'ht');assert.equal(t.n['veh/std/ht.dfv.gz'],3);assert.equal(t.warnings.length,0);console.log('OK deux coupures puis réponse : modèle chargé au troisième essai')}
 {const t=net(id=>id==='ht'),V=await t.G.VEHP;assert.equal(V.ht,undefined);assert.equal(Object.keys(V).length,ids.length-1);assert.equal(t.G.vehOk('ht'),false);assert.equal(await t.G.vehNeed(['ht','cp']),false);t.back();
  const k=t.n['veh/std/ht.dfv.gz'];assert.deepEqual(await Promise.all([t.G.vehNeed(['ht']),t.G.vehNeed(['ht'])]),[true,true]);assert.equal(t.n['veh/std/ht.dfv.gz'],k+1);assert.equal(t.G.VEH.ht.id,'ht');console.log('OK modèle absent puis réseau revenu : redemandé une seule fois, chargé')}
 {const t=net(()=>true),V=await t.G.VEHP;assert.deepEqual(V,{});t.back();assert.equal(await t.G.vehNeed(['ht']),true);console.log('OK rien au départ, puis réseau revenu')}
 // Navigateur sans DecompressionStream : même contenu, à l'octet près.
 {const zlib=require('node:zlib'),t=net(()=>false,true);await t.G.VEHP;assert.equal(t.warnings.length,0);let ms=0;for(const q of ['std','xq'])for(const id of ids){const z=await fs.readFile(path.join(root,'veh',q,id+'.dfv.gz')),t0=performance.now(),b=Buffer.from(t.G.gunz(new Uint8Array(z)));ms+=performance.now()-t0;assert(b.equals(zlib.gunzipSync(z)),q+' '+id)}
  for(const o of [{level:0},{strategy:zlib.constants.Z_FIXED},{level:1}]){const src=Buffer.from('abcabcabc'.repeat(9000)+'fin');assert(Buffer.from(t.G.gunz(new Uint8Array(zlib.gzipSync(src,o)))).equals(src))}console.log('OK sans DecompressionStream',ids.length*2,'paquets identiques,',Math.round(ms),'ms')}
})().catch(e=>{console.error(e);process.exitCode=1});
