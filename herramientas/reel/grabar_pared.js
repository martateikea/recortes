// Graba fotogramas del recorrido por la pared de la web en móvil.
// Uso: node grabar_pared.js RUTA_INDEX_HTML CARPETA_FOTOGRAMAS
// Crea una copia temporal de la página (junto al original, para que carguen img/) con un gancho para mover la cámara.
const {chromium}=require('playwright');const fs=require('fs');const path=require('path');
const [src,out]=process.argv.slice(2); fs.mkdirSync(out,{recursive:true});
let s=fs.readFileSync(src,'utf8');
const a='buildMap(); centerOn(COL[2], ROW[1]); route();';
if(!s.includes(a)) throw new Error('no encuentro la cámara en index.html');
s=s.replace(a,a+"\nwindow.__cam=(x,y,ns)=>{s=ns;centerOn(x,y)};window.__open=openDetail;")
 .replace('<style>','<style>.hint,.hud{display:none!important}');
const tmp=path.join(path.dirname(src),'_grabar.html'); fs.writeFileSync(tmp,s);
const ease=t=>t<.5?4*t*t*t:1-Math.pow(-2*t+2,3)/2;
// [x,y,zoom] en coordenadas de la pared y duración en segundos
const K=[
 {to:[1450,900,.55],d:.8},   // portada
 {to:[2010,900,.55],d:1.2},  // Ártico
 {to:[2700,880,.2],d:1.6},   // se aleja: la pared entera
 {to:[2700,880,.2],d:.5},
 {to:[3130,880,.85],d:1.5},  // Aquí no hay Ctrl+Z
 {to:[3130,880,.85],d:.7},
];
(async()=>{const b=await chromium.launch();
const p=await (await b.newContext({viewport:{width:390,height:640},deviceScaleFactor:2,isMobile:true,hasTouch:true})).newPage();
await p.goto('file://'+tmp); await p.waitForTimeout(2500);
let cur=[1450,900,.55],f=0;const FPS=30;
for(const k of K){const n=Math.round(k.d*FPS),from=cur;
 for(let i=1;i<=n;i++){const t=ease(i/n);
  const z=Math.exp(Math.log(from[2])+(Math.log(k.to[2])-Math.log(from[2]))*t);
  await p.evaluate(([x,y,z])=>window.__cam(x,y,z),[from[0]+(k.to[0]-from[0])*t,from[1]+(k.to[1]-from[1])*t,z]);
  await p.screenshot({path:`${out}/f${String(f++).padStart(4,'0')}.png`});}
 cur=k.to;}
console.log('fotogramas',f);await b.close();fs.unlinkSync(tmp);})();
