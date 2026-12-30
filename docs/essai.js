/* Essai de performance, chargé à la demande par index.html (Paramètres : Compteur sur Oui, puis « Lancer »). Rien n'est chargé ni exécuté en partie normale.
   Il monte toujours la même mêlée dans l'arène choisie : 8 voitures (6 en xHigh sur téléphone), 3 épaves en feu, un moteur en feu, le joueur qui fume en roulant.
   1. Voitures neuves. 2. La tenue : mêlée abîmée, chocs réguliers, avec les réglages du joueur (images par seconde, résolution auto), relevée par tranches de 5 s : c'est le chiffre qui compte.
   3. Le coût de chaque élément, retiré seul puis remis, quatre fois de suite : un téléphone qui ralentit ralentit autant les deux côtés de la comparaison. Gain marqué « ? » quand les quatre passages ne s'accordent pas. Un objet retiré l'est du dessin seulement :
   la simulation continue. 4. Repos, écran presque vide, puis la référence encore : si elle remonte, c'est l'appareil qui avait ralenti. Tout est remis en place à la fin.
   Banc : tools/regression/essai_web.js. k : durée des mesures (1 par défaut, plus court dans le banc). */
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
 let S=[],hide=[],M=null,t0=0,dr=0,tr=0,sa=0,ha=0,hits=0,vide=false,vides=false,un1=false,wait=[],last=0;
 const P=()=>D.player,ENT=t=>{const dt=Math.min(.1,(t-last)/1000||0);last=t;if(!S.length)return;D.state='play';
  for(const s of S){const c=s.c;c.x=s.x;c.z=s.z;c.h=s.h;c.vx=c.vz=c.w=0;c.lastHitT=D.simT;if(s.w)c.deadT=D.simT-10;else if(s.d)c.hp=s.p?56:30;if(s.f&&s.d)c.efT=D.simT+9}
  if(!S[0].d)return;
  /* fumée du joueur telle qu'il la traverse en roulant : même débit et même taille que Car.emit, repoussée vers la caméra */
  {const c=P(),s=Math.sin(c.h),o=Math.cos(c.h);sa+=dt*6.4;while(sa>=1){sa--;const[x,y,z]=c.w2(c.engPos[0]+(Math.random()-.5)*.6,c.engPos[1],c.engPos[2]);D.PSY.smoke.emit(x,y,z,-s*9,1.6,-o*9,2.2,.5,2.4,.3,.3,.29,.6,-.35)}}
  if(hits&&(ha+=dt)>hits){ha=0;hit(S[Math.random()*S.length|0].c,40000,4)}};
 const hit=(c,E,v)=>{const a=Math.random()*6.283,[x,,z]=c.w2(Math.sin(a)*c.W/2,0,Math.cos(a)*c.L/2),l=Math.hypot(c.x-x,c.z-z)||1;c.hurt(x,z,(c.x-x)/l,(c.z-z)/l,E,null,false,c.m*v)};
 B.ESS=t=>{if(t===undefined){if(M&&M.t)M.js+=performance.now()-t0;return}t0=performance.now();ENT(t);for(const w of wait.splice(0))w();if(!M)return;if(!M.t){M.t=M.e=t;M.n=M.js=dr=tr=0;return}M.n++;M.e=t;if(t-M.t>=M.ms&&M.n>=3){const m=M;M=null;m.ok({ms:(m.e-m.t)/m.n,js:m.js/m.n,d:dr/m.n,k:tr/m.n/1e3,at:(m.t+m.e)/2})}};
 const img=()=>new Promise(r=>wait.push(r)),pause=async(ms,jeu)=>{const e=performance.now()+ms,f=jeu?D.simT+ms/1e3:0;do{await img();if(stop||document.hidden)throw 0}while(performance.now()<e||D.simT<f)},mes=async(ms,cal)=>{await pause(cal);const r=await new Promise((ok,no)=>{M={ms,ok};const i=setInterval(()=>{if(!M)clearInterval(i);else if(stop||document.hidden){clearInterval(i);M=null;no(0)}},200)});return r};
 const u0=R.info.update,r0=R.render,hors=(L,f)=>{const v=L.filter(o=>o.visible);for(const o of v)o.visible=false;try{return f()}finally{for(const o of v)o.visible=true}};
 let out=null,err=null;const remet=[],cap=B.fpA()?3:B.fpL();
 try{
  /* même grille, même casse à chaque essai */
  let s=4242;Math.random=()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
  const A=B.ids(),NV=Math.min(8,B.max),IDS=['g1','cz','jp','tg','mx','u1','o2','tr'].filter(i=>A.includes(i)).slice(0,NV);for(const i of A)if(IDS.length<NV&&!IDS.includes(i))IDS.push(i);B.go(IDS[0],IDS.length-1,IDS);await B.startGame();if(D.state!=='count')throw Error('la partie ne démarre pas');
  const MES={ar:0,fp:1,res:100,dl:5};Object.assign(QS,MES);B.cam.mode=0;Object.assign(D.WX,{kind:'clear',c:0,r:0,f:0,wet:0,next:1e9});document.getElementById('hud').hidden=document.getElementById('ctrl').hidden=true;
  R.info.update=function(n,m,i){u0.call(this,n,m,i);dr++;if(m===4)tr+=i*(un1?Math.min(n,3):n)/3};
  R.render=function(a,b){if(vide&&a===scene)return R.clear();return a===scene&&hide.length?hors(hide,()=>r0.call(R,a,b)):r0.call(R,a,b)};
  B.dpr=1;B.setPR();
  /* place : devant la caméra, dans l'endroit le plus dégagé près du centre ; [x, z devant le joueur, cap, épave, moteur en feu] */
  const G=[[0,0,0],[-3.8,7,.6,1],[3.8,9.5,-2.2,0,1],[-6.5,16,2.4],[1.5,20,1.2,1],[8,26,-.5,1],[-4,32,2.9],[3,40,-1.1]],at=(p,g)=>{const a=Math.sin(p[2]),b=Math.cos(p[2]);return[p[0]+a*g[1]+b*g[0],p[1]+b*g[1]-a*g[0]]};let best=null,bs=-1;
  for(let r=0;r<=36&&bs<NV;r+=6)for(let i=0;i<(r?12:1);i++)for(let h=0;h<12;h++){const p=[Math.sin(i*.5236)*r,Math.cos(i*.5236)*r,h*.5236];let n=-r/1e3;for(const g of G.slice(0,NV))if(B.startOk(...at(p,g)))n++;if(n>bs){bs=n;best=p}}
  S=D.cars.map((c,i)=>{const g=G[i],[x,z]=at(best,g);c.think=()=>{};c.hold=false;c.y=D.hgt(x,z);return{c,x,z,h:best[2]+g[2],w:0,p:i===0,f:g[4],q:g[3]}});
  const C=600*k,L=[],ref=[],go=async(n,a,b,cal)=>{say(`Essai ${++N} sur ${NB} : ${n}`);if(a)a();const r=await mes(2400*k,cal||C);if(b)b();r.n=n;return r};let N=0;
  const cr=S.map(s=>s.c.root),lot=new Set(B.QO.filter(o=>o.k==='gr'||o.k==='cr').map(o=>o.m)),psy=Object.values(D.PSY).map(p=>p.o),fixe=scene.children.filter(o=>!o.isLight&&!cr.includes(o)&&!lot.has(o)&&!psy.includes(o)&&o!==B.ground&&o!==D.sky&&!o.isCamera&&!B.DBP.some(p=>p.me===o)),
   qv=(c,v)=>()=>{QS[c]=v;B.qCounts()},cache=(l)=>()=>{hide=l},rien=()=>{hide=[]};
  /* voitures sans leurs triangles : mêmes ordres envoyés à la carte graphique, un seul triangle par dessin, ombres comprises ; l'écart avec « sans les autres voitures » est le prix des ordres.
     Avec les ordres répétés : le filtre GLF d'index.html coupé, donc un gain négatif = ce qu'il fait gagner */
  const rb=R.renderBufferDirect,gl=R.getContext(),dE=gl.drawElements,dI=gl.drawElementsInstanced,dA=gl.drawArrays,crs=new Set(cr),dc=new Map(),aCar=o=>{let v=dc.get(o);if(v===undefined){let a=o;while(a&&!crs.has(a))a=a.parent;dc.set(o,v=!!a)}return v};
  R.renderBufferDirect=function(c,sc,g,m,o,gr){un1=vides&&aCar(o);const r=rb.call(this,c,sc,g,m,o,gr);un1=false;return r};
  gl.drawElements=(m,c,t,o)=>dE.call(gl,m,un1?Math.min(c,3):c,t,o);gl.drawElementsInstanced=(m,c,t,o,n)=>dI.call(gl,m,un1?Math.min(c,3):c,t,o,n);gl.drawArrays=(m,o,c)=>dA.call(gl,m,o,un1?Math.min(c,3):c);
  remet.push(()=>{R.renderBufferDirect=rb;delete gl.drawElements;delete gl.drawElementsInstanced;delete gl.drawArrays;B.GLF.on=true});
  const n=cr.length,V=[['Sans fumée ni feu',cache(psy),rien],['Sans aucune ombre',()=>{R.shadowMap.autoUpdate=false},()=>{R.shadowMap.autoUpdate=true}],[`Sans les ${n-1} autres voitures`,cache(cr.slice(1)),rien],['Voitures sans leurs triangles',()=>{vides=true},()=>{vides=false}],['Avec les ordres répétés',()=>{B.GLF.on=false},()=>{B.GLF.on=true}],
   ['Sans herbe',qv('gr',0),qv('gr',q0.gr)],['Sans décor ni tribunes',cache(fixe),rien],['Sans le sol',cache([B.ground]),rien],['Image 2 fois moins fine',()=>{B.dpr=.7071;B.setPR()},()=>{B.dpr=1;B.setPR()}]];if(q0.fi)V.push(['Sans la finition',()=>{QS.fi=0;B.PFX.off()},()=>{QS.fi=q0.fi}]);if(QS.gr<1||!B.QO.some(o=>o.k==='gr'))V.splice(V.findIndex(v=>v&&v[0]==='Sans herbe'),1);
  const NB=V.length+12,neuf=await go('voitures neuves',0,0,2500*k);
  /* la casse : même graine, mêmes chocs */
  s=99;for(const o of S)for(let i=0;i<6;i++){if(o.c.alive)o.c.hp=100;hit(o.c,o.q?120000:60000,5)}for(const o of S){o.d=1;if(o.q&&o.c.alive){o.w=1;o.c.hp=0;o.c.die()}else o.c.hp=30}say('Essai : la mêlée s\'installe…');await pause(3500*k,1);
  /* lots des voitures abîmées refaits d'un coup : en partie, ils le sont par petites tranches, sur plusieurs secondes à 15 images/s ; la référence bougerait pendant les mesures */
  for(let i=0;i<6;i++){B.LOTK.job=null;for(const l of B.LOTS)if(l.dirt||!i){const J=l.make(true);let v;do v=J.next();while(!v.done);l.put(v.value);l.dirt=false;l.cs=0}await pause(1200*Math.max(k,.5),1);if(![...B.LOTS].some(l=>l.dirt))break}
  /* la tenue : réglages du joueur, un choc toutes les 2 s */
  Object.assign(QS,{ar:q0.ar,fp:q0.fp,res:q0.res});B.dpr=dpr0;B.setPR();hits=2;const tenue=[];for(let i=0;i<9;i++){say(`Essai ${++N} sur ${NB} : la tenue, ${i*5} s`);const r=await mes(5000*k,i?0:C);r.dpr=B.dpr;r.p=B.phK;r.f=B.fpL();tenue.push(r)}
  hits=0;Object.assign(QS,MES);B.phK=0;B.qCounts();B.dpr=1;B.setPR();await pause(2500*k,1);
  const RF='référence, tout affiché',moy=(A,c)=>A.reduce((a,r)=>a+r[c],0)/A.length,un=A=>({ms:moy(A,'ms'),js:moy(A,'js'),d:moy(A,'d'),k:moy(A,'k')});
  for(const v of V){say(`Essai ${++N} sur ${NB} : ${v[0]}`);const A=[],Z=[];for(let i=0;i<4;i++){A.push(await mes(600*k,250*k));v[1]();Z.push(await mes(600*k,250*k));v[2]()}
   const l=un(Z),g=A.map((a,i)=>a.ms-Z[i].ms);l.n=v[0];l.g=moy(A,'ms')-l.ms;l.e=Math.sqrt(g.reduce((a,x)=>a+(x-l.g)**2,0)/12)/* erreur type sur quatre écarts */;l.sur=l.e<Math.max(1.5,Math.abs(l.g)*.35);ref.push(un(A));L.push(l)}
  say(`Essai ${++N} sur ${NB} : repos`);vide=true;await pause(12000*k);vide=false;const repos=await go(RF,0,0,300*k);
  L.sort((a,b)=>b.g-a.g);out={neuf,tenue,ref,L,repos,cap,taille:[R.domElement.width,R.domElement.height],places:Math.ceil(bs),n:S.length}
 }catch(e){err=e;if(e)console.error(e)}
 /* tout remettre */
 B.ESS=null;M=null;Math.random=rnd0;R.info.update=u0;R.render=r0;R.shadowMap.autoUpdate=true;for(const f of remet)f();for(const c in q0)if(c!=='fc')QS[c]=q0[c];B.dpr=dpr0;B.phK=0;B.setPR();B.qCounts();B.back();if(lock)lock.release().catch(()=>{});
 if(!out&&!err){ui.remove();return null}
 const f1=v=>Math.round(1000/v),ms=v=>v.toFixed(v<10?1:0).replace('.',','),sg=v=>(v<0?'− ':'+ ')+ms(Math.abs(v)),row=(n,r,g,c)=>`<tr${c?' class="r"':''}><td>${n}</td><td>${f1(r.ms)}</td><td>${g}</td></tr>`;
 const pn=el('div',ui);pn.className='pn';ui.querySelector('.hd').remove();
 if(!out)pn.innerHTML=`<div class="in"><h2>Essai interrompu</h2><p>${String(err&&err.message||err).slice(0,200)}</p><div class="bt"><button class="pri">Fermer</button></div></div>`;
 else{const m=out.ref.reduce((a,r)=>({ms:a.ms+r.ms/out.ref.length,js:a.js+r.js/out.ref.length,d:a.d+r.d/out.ref.length,k:a.k+r.k/out.ref.length}),{ms:0,js:0,d:0,k:0}),d=new Date(document.lastModified),z=v=>String(v).padStart(2,'0');out.m=m;
  const f0=out.tenue.map(r=>f1(r.ms)),der=out.tenue[8],vir=v=>String(+v.toFixed(2)).replace('.',',');
  pn.innerHTML=`<div class="in"><h2>Essai · ${B.nom}</h2><p>${['Low','Standard','High','xHigh'][q0.mat]} · ${out.n} voitures · ${['30 images/s au plus','60 images/s au plus','sans limite','60 images/s, sinon 30'][out.cap]} · jeu du ${z(d.getDate())}/${z(d.getMonth()+1)} ${z(d.getHours())}:${z(d.getMinutes())}</p>
<p>Tenue en mêlée, img/s par tranche de 5 s :<br><b style="color:#f3ead8;font-size:21px;word-spacing:8px">${f0.join(' ')}</b><br>${out.cap===3?`Visé ${out.tenue.map(r=>r.f?60:30).join(' ')}<br>`:''}Résolution ${out.tenue.map(r=>vir(r.dpr)).join(' ')}${der.p?' · allégé '+der.p:''} · ${ms(der.js)} ms de calcul</p>
<table><tr><th>Sans limite, en ${out.taille.join('×')}</th><th style="width:52px">img/s</th><th style="width:74px">gain ms</th></tr>${row('Voitures neuves',out.neuf,'',1)}${row('Mêlée abîmée (référence)',m,'',1)}${out.L.map(l=>row(l.n,l,l.sur?sg(l.g):'?')).join('')}${row('Référence après repos',out.repos,'',1)}</table>
<p>Référence : ${out.ref.map(r=>f1(r.ms)).join(', ')} img/s.<br>Une image : ${ms(m.ms)} ms, dont ${ms(m.js)} de calcul · ${Math.round(m.d)} dessins · ${Math.round(m.k)} k triangles.</p><div class="bt"><button class="pri">Fermer</button></div></div>`;console.log('ESSAI '+JSON.stringify(out))}
 pn.querySelector('button').onclick=()=>ui.remove();return out};
