#!/usr/bin/env node
// Depuis la racine, avec Chromium et Playwright : node tools/regression/alaska_glace.js
// Éprouve le vrai shader aux mêmes points du lac pendant toute la montée de l'usure.
const fs = require('node:fs'), assert = require('node:assert/strict');
const { chromium } = require('playwright');
const read = f => fs.readFileSync(f, 'utf8');
const web = read('docs/index.html');
const shared = read('shaders/inc/alaska_ice.gdshaderinc');
const thin = read('shaders/alaska_thin.gdshader');
const block = name => web.split('const ' + name + '=`')[1].split('`;')[0];
const crack = block('AK_BREAK');
assert.equal(crack.replaceAll('texture2D(tIce,', 'texture(ice_tex,'),
  thin.slice(thin.indexOf('// Géométrie'), thin.indexOf('void fragment')).trim());
assert.equal(block('AK_ICE').replaceAll('texture2D(', 'texture('),
  shared.slice(shared.indexOf('uniform sampler2D')).trim().replace(' : filter_linear_mipmap, repeat_enable', ''));
for (const name of ['depth', 'glace']) {
  const file = 'alaska_' + name + '.webp';
  assert(fs.readFileSync('docs/maps/' + file).equals(fs.readFileSync('assets/arenas/' + file)));
}
assert(web.includes("detailMap('depth')") && web.includes("'maps/alaska_'+channel+'.webp'"));
const data = fs.readFileSync('docs/maps/alaska_decor.bin');
let faces = 0;
for (let o = 8; o < data.length;) {
  const n = data.readUInt32LE(o + 4), m = data.readUInt32LE(o + 8);
  const end = o + 16 + n * 14 + (n & 1) * 2;
  if (data[o] === 0 && data[o + 3] === 1) {
    assert.equal(data[o + 1], 2);
    for (let j = 0; j < n; j++) {
      const z = data.readInt16LE(o + 20 + j * 6) / (1 << data[o + 2]);
      assert(z > 78, 'Glace décorative dans la zone jouable');
      assert.equal(data[end - n - (n & 1) + j] & 15, 3);
    }
    for (let j = 0; j < m; j++) assert(data.readUInt16LE(end + 2 * j) < n);
    faces += m / 3;
  }
  o = end + m * 2;
}
assert(faces > 0);
(async () => {
  const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  try {
    const page = await browser.newPage();
    const counts = await page.evaluate(async ({crack, image}) => {
      const canvas = document.createElement('canvas');
      canvas.width = canvas.height = 256;
      const gl = canvas.getContext('webgl2', {premultipliedAlpha:false, antialias:false});
      const program = gl.createProgram();
      function attach(type, code) {
        const shader = gl.createShader(type);
        gl.shaderSource(shader, '#version 300 es\nprecision highp float;\n' + code);
        gl.compileShader(shader);
        if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(shader));
        gl.attachShader(program, shader);
      }
      attach(gl.VERTEX_SHADER, 'void main(){gl_Position=vec4(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.,0.,1.);}');
      attach(gl.FRAGMENT_SHADER, `uniform sampler2D tIce;uniform vec4 state;out vec4 color;
        #define texture2D texture
        ${crack}
        void main(){
          float size=state.x>.5?1.:(1.6+3.2*state.y)/4.8;
          vec2 uv=(gl_FragCoord.xy/128.-1.)/size;
          color=ice_break(uv,vec3(0.),state,state.w,vec3(0.,1.,0.),vec3(.5),vec3(.4),vec3(1.,0.,0.));
        }`);
      gl.linkProgram(program);
      if (!gl.getProgramParameter(program, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(program));
      gl.useProgram(program);
      const img = new Image();
      img.src = 'data:image/webp;base64,' + image;
      await img.decode();
      gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, img);
      gl.generateMipmap(gl.TEXTURE_2D);
      function coverage(hole, wear, age) {
        gl.uniform4f(gl.getUniformLocation(program, 'state'), hole, wear, .3125, age);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const pixels = new Uint8Array(256 * 256 * 4);
        gl.readPixels(0, 0, 256, 256, gl.RGBA, gl.UNSIGNED_BYTE, pixels);
        if (gl.getError()) throw Error('Lecture WebGL');
        let n = 0;
        for (let j = 3; j < pixels.length; j += 4) if (pixels[j] >= 185) n++;
        return n;
      }
      return [0,.2,.4,.6,.8,1].map(k => coverage(0,k,0)).concat(coverage(1,1,1));
    }, {crack, image:fs.readFileSync('docs/maps/alaska_glace.webp').toString('base64')});
    assert.equal(counts[0], 0);
    for (let i = 1; i < counts.length; i++) assert(counts[i] > counts[i-1], counts.join(', '));
    console.log('GLACE OK', faces, 'triangles hors piste. Pixels d’alpha ≥ 185 par cinquième puis trou', counts);
  } finally { await browser.close(); }
})().catch(err => {console.error(err); process.exitCode = 1;});
