// Uso: node postal_rotulos.js CARPETA_SALIDA "Título" "Frase" "Remate"
const {chromium}=require('playwright');const path=require('path');
(async()=>{const [out,titulo,frase,remate]=process.argv.slice(2);const b=await chromium.launch();
const p=await (await b.newContext({viewport:{width:1080,height:1920}})).newPage();
const u=new URL('file://'+path.join(__dirname,'postal_rotulos.html'));u.search=new URLSearchParams({titulo,frase,remate:remate||''});
await p.goto(u.href);await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(600);
if(!await p.evaluate(()=>document.fonts.check('800 40px "Bricolage Grotesque"')))console.error('Aviso: no cargó la tipografía');
for(const id of ['titulo','frase'])await p.locator('#'+id).screenshot({path:`${out}/${id}.png`,omitBackground:true});
await b.close();})();
