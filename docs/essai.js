/* Essai de performance, chargé à la demande par index.html (Paramètres : Compteur sur Oui, puis « Lancer »). Rien n'est chargé ni exécuté en partie normale.
   Il monte toujours la même mêlée dans l'arène choisie : 8 voitures, 3 épaves en feu, un moteur en feu, le joueur qui fume en roulant. Il mesure la durée moyenne d'une image,
   d'abord voitures neuves, puis abîmées (référence, reprise quatre fois pour suivre la chauffe), puis en retirant un seul élément à la fois. Un objet retiré l'est du dessin seulement :
   la simulation continue. Tout est remis en place à la fin. Banc : tools/regression/essai_web.js. k : durée des mesures (1 par défaut, plus court dans le banc). */
window.dfEssai=async function(k=1){
 const D=window.__derby,B=D.essai,QS=B.QS,R=D.renderer,scene=D.scene,q0=Object.assign({},QS),dpr0=B.dpr,rnd0=Math.random,el=(t,p,h)=>{const e=document.createElement(t);if(h)e.innerHTML=h;if(p)p.appendChild(e);return e};
 const ui=el('div',document.body,`<style>#ess1{position:fixed;inset:0;z-index:30;touch-action:none;color:#f3ead8;font:17px/1.25 "Barlow Condensed",system-ui,sans-serif}
#ess1 .hd{position:absolute;left:12px;right:12px;top:calc(var(--sat) + 8px);display:flex;align-items:center;gap:10px;padding:8px 8px 8px 14px;border-radius:12px;background:#0b0907}
#ess1 .hd span{flex:1}#ess1 button{min-height:44px;padding:0 16px;border:0;border-radius:12px;background:#3a2d20;color:#f3ead8;font:700 18px "Barlow Condensed",system-ui,sans-serif}#ess1 button.pri{background:#ff6a13;color:#1a0f05}
#ess1 .pn{position:absolute;inset:0;overflow:auto;background:#0b0907;padding:calc(var(--sat) + 10px) 16px calc(var(--sab) + 12px);touch-action:pan-y}#ess1 .in{max-width:520px;margin:0 auto}
#ess1 h2{margin:0 0 4px;font:26px/1.1 Anton,Impact,sans-serif}#ess1 p{margin:0 0 8px;color:#d6c5a3}#ess1 table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums;margin:0 0 8px}
#ess1 th{font-weight:500;color:#d6c5a3;text-align:right;padding:4px 0}#ess1 td{padding:4px 0;border-top:1px solid #5c4934;text-align:right;white-space:nowrap}#ess1 td:first-child,#ess1 th:first-child{text-align:left;white-space:normal}#ess1 tr.r td{color:#efe0c2;font-weight:700}
#ess1 .bt{display:flex;gap:10px}#ess1 .bt button{flex:1}</style><div class="hd"><span role="status">Essai : chargement…</span><button>Arrêter</button></div>`);ui.id='ess1';
 const say=t=>{ui.querySelector('.hd span').textContent=t};let stop=false,lock=null;ui.querySelector('.hd button').onclick=()=>{stop=true};
 try{if(navigator.wakeLock)lock=await navigator.wakeLock.request('screen')}catch(e){}
 /* image par image : entretien de la scène, puis relevé. ESS(t) est appelé au début de la boucle du jeu, ESS() à la fin */
 let S=[],hide=[],shade=null,M=null,t0=0,dr=0,tr=0,sa=0,ha=0,hits=false,wait=[],last=0;
 const P=()=>D.player,ENT=t=>{const dt=Math.min(.1,(t-last)/1000||0);last=t;if(!S.length)return;D.state='play';
  for(const s of S){const c=s.c;c.x=s.x;c.z=s.z;c.h=s.h;c.vx=c.vz=c.w=0;c.lastHitT=D.simT;if(s.w)c.deadT=D.simT-10;else if(s.d)c.hp=s.p?56:30;if(s.f&&s.d)c.efT=D.simT+9}
  if(!S[0].d)return;
  /* fumée du joueur telle qu'il la traverse en roulant : même débit et même taille que Car.emit, repoussée vers la caméra */
  {const c=P(),s=Math.sin(c.h),o=Math.cos(c.h);sa+=dt*6.4;while(sa>=1){sa--;const[x,y,z]=c.w2(c.engPos[0]+(Math.random()-.5)*.6,c.engPos[1],c.engPos[2]);D.PSY.smoke.emit(x,y,z,-s*9,1.6,-o*9,2.2,.5,2.4,.3,.3,.29,.6,-.35)}}
  if(hits&&(ha+=dt)>.5){ha=0;hit(S[Math.random()*S.length|0].c,40000,4)}};
 const hit=(c,E,v)=>{const a=Math.random()*6.283,[x,,z]=c.w2(Math.sin(a)*c.W/2,0,Math.cos(a)*c.L/2),l=Math.hypot(c.x-x,c.z-z)||1;c.hurt(x,z,(c.x-x)/l,(c.z-z)/l,E,null,false,c.m*v)};
 B.ESS=t=>{if(t===undefined){if(M&&M.t)M.js+=performance.now()-t0;return}t0=performance.now();ENT(t);for(const w of wait.splice(0))w();if(!M)return;if(!M.t){M.t=M.e=t;M.n=M.js=dr=tr=0;return}M.n++;M.e=t;if(t-M.t>=M.ms&&M.n>=3){const m=M;M=null;m.ok({ms:(m.e-m.t)/m.n,js:m.js/m.n,d:dr/m.n,k:tr/m.n/1e3,at:(m.t+m.e)/2})}};
 const img=()=>new Promise(r=>wait.push(r)),pause=async(ms,jeu)=>{const e=performance.now()+ms,f=jeu?D.simT+ms/1e3:0;do{await img();if(stop||document.hidden)throw 0}while(performance.now()<e||D.simT<f)},mes=async(ms,cal)=>{await pause(cal);const r=await new Promise((ok,no)=>{M={ms,ok};const i=setInterval(()=>{if(!M)clearInterval(i);else if(stop||document.hidden){clearInterval(i);M=null;no(0)}},200)});return r};
 const u0=R.info.update,r0=R.render,s0=R.shadowMap.render,hors=(L,f)=>{const v=L.filter(o=>o.visible);for(const o of v)o.visible=false;try{return f()}finally{for(const o of v)o.visible=true}};
 let out=null,err=null;
 try{
  /* même grille, même casse à chaque essai */
  let s=4242;Math.random=()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
  const A=B.ids(),IDS=['g1','cz','jp','tg','mx','u1','o2','tr'].filter(i=>A.includes(i));for(const i of A)if(IDS.length<8&&!IDS.includes(i))IDS.push(i);B.go(IDS[0],IDS.length-1,IDS);await B.startGame();if(D.state!=='count')throw Error('la partie ne démarre pas');
  Object.assign(QS,{ar:0,fp:2,res:100,dl:5});B.cam.mode=0;Object.assign(D.WX,{kind:'clear',c:0,r:0,f:0,wet:0,next:1e9});document.getElementById('hud').hidden=document.getElementById('ctrl').hidden=true;
  R.info.update=function(n,m,i){u0.call(this,n,m,i);dr++;if(m===4)tr+=i*n/3};
  R.render=function(a,b){return a===scene&&hide.length?hors(hide,()=>r0.call(R,a,b)):r0.call(R,a,b)};
  R.shadowMap.render=function(a,b,c){return shade&&a.length?hors(shade(),()=>s0.call(this,a,b,c)):s0.call(this,a,b,c)};
  B.dpr=1;B.setPR();
  /* place : devant la caméra, dans l'endroit le plus dégagé près du centre ; [x, z devant le joueur, cap, épave, moteur en feu] */
  const G=[[0,0,0],[-3.8,7,.6,1],[3.8,9.5,-2.2,0,1],[-6.5,16,2.4],[1.5,20,1.2,1],[8,26,-.5,1],[-4,32,2.9],[3,40,-1.1]],at=(p,g)=>{const a=Math.sin(p[2]),b=Math.cos(p[2]);return[p[0]+a*g[1]+b*g[0],p[1]+b*g[1]-a*g[0]]};let best=null,bs=-1;
  for(let r=0;r<=36&&bs<G.length;r+=6)for(let i=0;i<(r?12:1);i++)for(let h=0;h<12;h++){const p=[Math.sin(i*.5236)*r,Math.cos(i*.5236)*r,h*.5236];let n=-r/1e3;for(const g of G)if(B.startOk(...at(p,g)))n++;if(n>bs){bs=n;best=p}}
  S=D.cars.map((c,i)=>{const g=G[i],[x,z]=at(best,g);c.think=()=>{};c.hold=false;c.y=D.hgt(x,z);return{c,x,z,h:best[2]+g[2],w:0,p:i===0,f:g[4],q:g[3]}});
  const T=3400*k,C=700*k,L=[],ref=[],go=async(n,a,b,cal)=>{say(`Essai ${++N} sur ${NB} : ${n}`);if(a)a();const r=await mes(T,cal||C);if(b)b();r.n=n;return r};let N=0;
  const cr=S.map(s=>s.c.root),lot=new Set(B.QO.filter(o=>o.k==='gr'||o.k==='cr').map(o=>o.m)),psy=Object.values(D.PSY).map(p=>p.o),fixe=scene.children.filter(o=>!o.isLight&&!cr.includes(o)&&!lot.has(o)&&!psy.includes(o)&&o!==B.ground&&o!==D.sky&&!o.isCamera&&!B.DBP.some(p=>p.me===o)),
   qv=(c,v)=>()=>{QS[c]=v;B.qCounts()},cache=(l)=>()=>{hide=l},rien=()=>{hide=[]};
  const V=[['Sans fumée ni feu',cache(psy),rien],['Sans aucune ombre',()=>{R.shadowMap.autoUpdate=false},()=>{R.shadowMap.autoUpdate=true}],['Sans ombre des voitures',()=>{shade=()=>cr},()=>{shade=null}],['Sans les 7 autres voitures',cache(cr.slice(1)),rien],0,
   ['Sans herbe',qv('gr',0),qv('gr',q0.gr)],['Sans public',qv('cr',0),qv('cr',q0.cr)],['Sans décor ni tribunes',cache(fixe),rien],['Sol uni, sans matières',cache([B.ground]),rien],0,
   ['Deux voitures de moins',()=>{hide=[cr[5],cr[6]];S[5].c.emit=()=>{}},()=>{hide=[];delete S[5].c.emit},3500*k],['Image 2 fois moins fine',()=>{B.dpr=.7071;B.setPR()},()=>{B.dpr=1;B.setPR()}]];if(q0.fi)V.push(['Sans la finition',()=>{QS.fi=0;B.PFX.off()},()=>{QS.fi=q0.fi}]);if(QS.gr<1||!B.QO.some(o=>o.k==='gr'))V.splice(V.findIndex(v=>v&&v[0]==='Sans herbe'),1);
  const NB=V.length+4;const neuf=await go('voitures neuves',0,0,2500*k);
  /* la casse : même graine, mêmes chocs */
  s=99;for(const o of S)for(let i=0;i<6;i++){if(o.c.alive)o.c.hp=100;hit(o.c,o.q?120000:60000,5)}for(const o of S){o.d=1;if(o.q&&o.c.alive){o.w=1;o.c.hp=0;o.c.die()}else o.c.hp=30}say('Essai : la mêlée s\'installe…');await pause(3500*k,1);
  /* lots des voitures abîmées refaits d'un coup : en partie, ils le sont par petites tranches, sur plusieurs secondes à 15 images/s ; la référence bougerait pendant les mesures */
  for(let i=0;i<6;i++){B.LOTK.job=null;for(const l of B.LOTS)if(l.dirt||!i){const J=l.make(true);let v;do v=J.next();while(!v.done);l.put(v.value);l.dirt=false;l.cs=0}await pause(1200*Math.max(k,.5),1);if(![...B.LOTS].some(l=>l.dirt))break}
  const RF='référence, tout affiché';ref.push(await go(RF));for(const v of V){if(!v)ref.push(await go(RF));else L.push(await go(v[0],v[1],v[2],v[3]))}ref.push(await go(RF));
  const chocs=await go('chocs en continu',()=>{hits=true},()=>{hits=false},2500*k);
  const rt=t=>{let i=0;while(i<ref.length-2&&t>ref[i+1].at)i++;const a=ref[i],b=ref[i+1];return a.ms+(b.ms-a.ms)*Math.max(0,Math.min(1,(t-a.at)/(b.at-a.at)))};for(const l of L.concat(chocs))l.g=rt(l.at)-l.ms;L.sort((a,b)=>b.g-a.g);out={neuf,ref,L,chocs,taille:[R.domElement.width,R.domElement.height],places:Math.ceil(bs),n:S.length}
 }catch(e){err=e;if(e)console.error(e)}
 /* tout remettre */
 B.ESS=null;M=null;Math.random=rnd0;R.info.update=u0;R.render=r0;R.shadowMap.render=s0;R.shadowMap.autoUpdate=true;for(const c in q0)if(c!=='fc')QS[c]=q0[c];B.dpr=dpr0;B.setPR();B.qCounts();B.back();if(lock)lock.release().catch(()=>{});
 if(!out&&!err){ui.remove();return null}
 const f1=v=>Math.round(1000/v),ms=v=>v.toFixed(v<10?1:0).replace('.',','),sg=v=>(v<0?'− ':'+ ')+ms(Math.abs(v)),row=(n,r,g,c)=>`<tr${c?' class="r"':''}><td>${n}</td><td>${f1(r.ms)}</td><td>${g}</td></tr>`;
 const pn=el('div',ui);pn.className='pn';ui.querySelector('.hd').remove();
 if(!out)pn.innerHTML=`<div class="in"><h2>Essai interrompu</h2><p>${String(err&&err.message||err).slice(0,200)}</p><div class="bt"><button class="pri">Fermer</button></div></div>`;
 else{const m=out.ref.reduce((a,r)=>({ms:a.ms+r.ms/out.ref.length,js:a.js+r.js/out.ref.length,d:a.d+r.d/out.ref.length,k:a.k+r.k/out.ref.length}),{ms:0,js:0,d:0,k:0}),d=new Date(document.lastModified),z=v=>String(v).padStart(2,'0');out.m=m;
  pn.innerHTML=`<div class="in"><h2>Essai · ${B.nom}</h2><p>${['Low','Standard','High','xHigh'][q0.mat]} · ${out.taille.join('×')} · ${out.n} voitures · jeu du ${z(d.getDate())}/${z(d.getMonth()+1)} ${z(d.getHours())}:${z(d.getMinutes())}</p>
<table><tr><th>Ce qui est affiché</th><th style="width:52px">img/s</th><th style="width:74px">gain ms</th></tr>${row('Voitures neuves',out.neuf,'',1)}${row('Mêlée abîmée (référence)',m,'',1)}${out.L.map(l=>row(l.n,l,sg(l.g))).join('')}${row('Avec des chocs en continu',out.chocs,sg(out.chocs.g))}</table>
<p>Référence, du début à la fin : ${out.ref.map(r=>f1(r.ms)).join(', ')} img/s.<br>Une image : ${ms(m.ms)} ms, dont ${ms(m.js)} ms de calcul · ${Math.round(m.d)} dessins · ${Math.round(m.k)} k triangles.<br>Voitures neuves : ${ms(out.neuf.js)} ms de calcul · ${Math.round(out.neuf.d)} dessins · ${Math.round(out.neuf.k)} k triangles.<br>Avec des chocs : ${ms(out.chocs.js)} ms de calcul · ${Math.round(out.chocs.d)} dessins.</p><div class="bt"><button class="pri">Fermer</button></div></div>`;console.log('ESSAI '+JSON.stringify(out))}
 pn.querySelector('button').onclick=()=>ui.remove();return out};
