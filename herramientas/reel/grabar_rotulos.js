// Captura cada <section> de rotulos.html como PNG de 1080×1920 (con transparencia en los rótulos sobre vídeo).
// Uso: node grabar_rotulos.js rotulos.html CARPETA
const {chromium}=require('playwright');
(async()=>{const [src,out]=process.argv.slice(2);const b=await chromium.launch();
const p=await (await b.newContext({viewport:{width:1080,height:1920}})).newPage();
await p.goto('file://'+src); await p.evaluate(()=>document.fonts.ready); await p.waitForTimeout(800);
const ok=await p.evaluate(()=>document.fonts.check('800 40px "Bricolage Grotesque"'));
if(!ok) console.error('Aviso: no ha cargado la tipografía Bricolage Grotesque');
for(const id of await p.$$eval('section',s=>s.map(x=>x.id))){
  await p.locator('#'+id).screenshot({path:`${out}/${id}.png`,omitBackground:true});}
await b.close();})();
