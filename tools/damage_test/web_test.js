// Scène de test des dégâts (version web) : mêmes chocs aux mêmes endroits que damage_test.gd, même graine.
// Servir docs/ en HTTP, puis : DURL=http://localhost:8765/index.html node web_test.js <sortie> <q 0 Low|1 Standard|2 High|3 xHigh> <ids,...> [fps]
// (fps : 8 voitures très abîmées, images par seconde sur 10 s ; SH=avant,gros : sous-ensemble des chocs)
const {chromium}=require('playwright');const fs=require('fs');
const OUT=process.argv[2],Q=+process.argv[3],IDS=(process.argv[4]||'ht,cy,jp').split(','),FPS=process.argv[5]==='fps';
const URL=process.env.DURL||'http://localhost:8765/index.html';
const SHOCKS0=['avant','arriere','cote','coin','tonneau','gros'],SHOCKS=process.env.SH?process.env.SH.split(','):SHOCKS0;
fs.mkdirSync(OUT,{recursive:true});
(async()=>{
 const b=await chromium.launch({args:['--use-angle=vulkan','--ignore-gpu-blocklist','--enable-unsafe-swiftshader']});
 for(const id of (FPS?['fps']:IDS)){
  const p=await b.newPage({viewport:{width:960,height:600},deviceScaleFactor:1});
  p.on('pageerror',e=>console.log('E:',e.message));p.on('console',m=>{if(m.type()==='error')console.log('C:',m.text().slice(0,300))});
  await p.addInitScript(q=>{const QP=[{mat:0,res:60,sh:1,rf:0,gr:0,cr:40,dc:40,pt:50,li:0,tx:0,lod:3},{mat:1,res:100,sh:3,rf:0,gr:0,cr:80,dc:70,pt:75,li:0,tx:1,lod:2},{mat:2,res:100,sh:5,rf:1,gr:70,cr:100,dc:100,pt:100,li:2,tx:2,lod:2},{mat:3,res:100,sh:5,rf:2,gr:100,cr:100,dc:100,pt:100,li:2,tx:3,lod:1}];
   localStorage.setItem('bf_qset',JSON.stringify(QP[q]));localStorage.setItem('bf_arena','0');localStorage.setItem('bf_night','false');localStorage.setItem('bf_wx','"clear"');
   let s=1234567;window.__seed=v=>{s=v>>>0};Math.random=()=>{s+=0x6D2B79F5;let t=s;t=Math.imul(t^t>>>15,t|1);t^=t+Math.imul(t^t>>>7,t|61);return((t^t>>>14)>>>0)/4294967296}},Q);
  await p.goto(URL,{timeout:0,waitUntil:'commit'});
  await p.waitForFunction(()=>window.LDT&&!LDT.on&&window.__derby,null,{timeout:900000});
  await p.addStyleTag({content:'body>*:not(#gl){visibility:hidden!important}'});
  if(FPS){await fpsRun(p);await p.close();continue}
  for(let k=0;k<SHOCKS.length;k++){
   await p.evaluate(([id,sh])=>{const D=__derby;__seed(4242);D.clearMatch();D.state='spect';
    const c=new D.Car(id,{name:'T',isP:false,liv:{base:0x2b5fae,t:0,c2:0,c3:0},num:7,cargo:0xd2cab6});c.x=0;c.z=0;c.y=c.gP=D.hgt(0,0);c.h=0;c.hold=true;D.cars.push(c);window.TC=c;
    const T=c.T,L=T.L,W=T.W,m=c.m,E=d=>d*T.armor*Math.pow(m,.32)*205;  // énergie pour d de dégâts
    const hit=(lx,lz,nx,nz,d)=>{const sh2=Math.sin(c.h),ch=Math.cos(c.h),px=c.x+lx*ch+lz*sh2,pz=c.z-lx*sh2+lz*ch;c.hurt(px,pz,nx,nz,E(d),null,false,m*Math.max(4,d*.35));c.hp=100};
    const S={avant:()=>{for(let i=0;i<3;i++)hit(0,L/2,0,-1,20)},arriere:()=>{for(let i=0;i<3;i++)hit(0,-L/2,0,1,20)},cote:()=>{for(let i=0;i<3;i++)hit(W/2,.1,-1,0,20)},
     coin:()=>{for(let i=0;i<3;i++)hit(W*.42,L*.46,-.6,-.8,22)},tonneau:()=>{for(let i=0;i<2;i++){c.roll(8,3);c.hp=100;c.flip=0;c.rl=0;c.pit=0;c.rw=0;c.vy=0}},
     gros:()=>{hit(0,L/2,0,-1,60);hit(.2,L/2,0,-1,35)}};
    S[sh]();c.vx=c.vz=0;},[id,SHOCKS[k]]);
   // laisse les pièces se poser et battre (1,5 s de jeu)
   await p.evaluate(()=>new Promise(r=>{let n=0;const f=()=>{if(++n>45)return r();requestAnimationFrame(f)};f()}));
   await p.evaluate(sh=>{const c=TC,T=c.T,L=T.L,y=T.ride+T.H*.5;const V={avant:[2.2,1.5,L*.5+2.6],arriere:[-2.2,1.5,-L*.5-2.6],cote:[3.9,1.4,.4],coin:[2.9,1.4,L*.5+1.9],tonneau:[2.7,3.0,2.7],gros:[1.6,1.2,L*.5+2.6]}[sh];
    __derby.DBG.cam=[c.x+V[0],c.y+V[1],c.z+V[2],c.x,c.y+y,c.z]},SHOCKS[k]);
   await p.evaluate(()=>new Promise(r=>{let n=0;const f=()=>{if(++n>4)return r();requestAnimationFrame(f)};f()}));
   await p.screenshot({path:`${OUT}/${id}_q${Q}_${SHOCKS0.indexOf(SHOCKS[k])}_${SHOCKS[k]}.png`,timeout:300000});
   console.log('ok',id,Q,SHOCKS[k]);
  }
  await p.close();
 }
 await b.close();
})();

// 8 voitures très abîmées, caméra fixe, images par seconde sur 10 s
async function fpsRun(p){
 await p.evaluate(()=>{const D=__derby;__seed(99);D.clearMatch();D.state='spect';const ids=['ht','cy','jp','x4','rc','wg','sd','pk'];
  ids.forEach((id,i)=>{const c=new D.Car(id,{name:'T'+i,isP:false,liv:{base:0x2b5fae+i*4000,t:0,c2:0,c3:0},num:i+2,cargo:0xd2cab6});const a=i/8*6.283;c.x=Math.cos(a)*9;c.z=Math.sin(a)*9;c.y=c.gP=D.hgt(c.x,c.z);c.h=a;c.hold=true;D.cars.push(c);
   const T=c.T,m=c.m,E=d=>d*T.armor*Math.pow(m,.32)*205,hit=(lx,lz,nx,nz,d)=>{const s=Math.sin(c.h),k=Math.cos(c.h);c.hurt(c.x+lx*k+lz*s,c.z-lx*s+lz*k,nx,nz,E(d),null,false,m*6);c.hp=100};
   for(let j=0;j<2;j++){hit(0,T.L/2,0,-1,22);hit(0,-T.L/2,0,1,22);hit(T.W/2,0,-1,0,20);hit(-T.W/2,.3,1,0,20);hit(T.W*.4,T.L*.45,-.6,-.8,18)}c.roll(7,3);c.hp=100;c.flip=0;c.rl=0;c.pit=0;c.rw=0});
  D.DBG.cam=[0,9,17,0,.8,0]});
 await p.evaluate(()=>new Promise(r=>setTimeout(r,3000)));
 const r=await p.evaluate(()=>new Promise(res=>{let n=0;const t0=performance.now();const f=()=>{n++;if(performance.now()-t0<10000)requestAnimationFrame(f);else res({fps:n/((performance.now()-t0)/1000),calls:__derby.renderer.info.render.calls,tris:__derby.renderer.info.render.triangles})};requestAnimationFrame(f)}));
 console.log('FPS',JSON.stringify(r));
}
