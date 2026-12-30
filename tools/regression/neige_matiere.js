#!/usr/bin/env node
// Alaska, matière High/xHigh. Depuis la racine, node tools/regression/neige_matiere.js
// Compare les deux blocs GLSL, puis les exerce sous WebGL2 sur un profil en U connu.
// Les canaux de la cible codent la hauteur du bord en mm, le reflet et la lumière.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { chromium } = require('playwright');
const web = fs.readFileSync('docs/index.html', 'utf8');
const gd = fs.readFileSync('shaders/ground_snow.gdshader', 'utf8');
const block = web.split('const AKPOWDER=`')[1].split('`;')[0];
const compact = s => s.replace(/\/\/[^\n]*/g, '').replace(/\s/g, '').replaceAll('akCrystalHash', 'crystal_hash');
assert.equal(compact(block), compact(gd.slice(gd.indexOf('vec4 snow_banks'), gd.indexOf('vec3 lin_srgb'))));
const noise = web.match(/const AKN='([^']+)'/)[1];
const hash = web.match(/float akCrystalHash\(vec2 cell\)\{[^}]+}/)[0];

(async () => {
  const b = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    const page = await b.newPage();
    const [fresh, filled, flat, turned, far, off] = await page.evaluate(({ noise, hash, block }) => {
      const c = document.createElement('canvas');
      c.width = c.height = 256;
      const gl = c.getContext('webgl2', { antialias: false });
      const prog = gl.createProgram();
      function add(type, source) {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, '#version 300 es\n' + source);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
        gl.attachShader(prog, shader);
      }
      add(gl.VERTEX_SHADER, 'void main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}');
      add(gl.FRAGMENT_SHADER, `precision highp float;
uniform float loss, angle, px, detail;
out vec4 color;
float rut(vec2 p){return max(0.,min(.12,.30-abs(p.x+27.))-loss);}
${noise}
${hash}
${block}
void main(){
 vec2 p=gl_FragCoord.xy/160.-vec2(27.8,36.);
 vec3 eye=normalize(vec3(angle,1.,1.)),key=normalize(vec3(-.8,.22,-.6));
 float rim;vec2 q=snow_edge(p,vec2(0.,-1.),detail,rim);
 vec3 light=snow_light(vec3(0.,1.,0.),eye,key,1.,rut(q),rim,0.,0.);
 color=vec4(rim*1000./255.,snow_flash(p,eye,key,px),light.r*.35,1.);
}`);
      gl.linkProgram(prog);
      if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(prog));
      gl.useProgram(prog);
      gl.disable(gl.DITHER);
      function run(loss, angle = 0, px = 0.008, detail = 1) {
        for (const [k,v] of Object.entries({loss,angle,px,detail})) gl.uniform1f(gl.getUniformLocation(prog,k),v);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const data = new Uint8Array(256*256*4);
        gl.readPixels(0,0,256,256,gl.RGBA,gl.UNSIGNED_BYTE,data);
        let rim = 0, center = 0, total = 0, glints = 0, floor = 0, edge = 0;
        for (let i=0; i<data.length; i+=4) {
          const x = (i/4)%256;
          rim = Math.max(rim,data[i]);
          total += data[i];
          if (data[i+1]>10) glints++;
          if (x===128) { center += data[i]; floor += data[i+2]; }
          if (data[i]>35) edge = Math.max(edge,data[i+2]);
        }
        return {rim,center,total,glints,floor:floor/256,edge};
      }
      return [run(0),run(.08),run(.12),run(0,.7),run(0,0,.06),run(0,0,.008,0)];
    }, {noise,hash,block});
    console.log({fresh,filled,flat,turned,far});
    assert(fresh.rim > 40 && fresh.rim <= 120 && fresh.center === 0 && fresh.floor < fresh.edge);
    assert(fresh.total > filled.total && filled.total > 0 && flat.total === 0 && off.total === 0);
    assert(fresh.glints > 0 && fresh.glints !== turned.glints && far.glints === 0);
    assert.equal(fresh.total,turned.total);
    console.log('MATIÈRE NEIGE OK');
  } finally { await b.close(); }
})().catch(err => { console.error(err); process.exitCode = 1; });
