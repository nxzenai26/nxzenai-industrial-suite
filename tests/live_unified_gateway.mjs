import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
const base=process.env.NXZENAI_TEST_BASE||'http://127.0.0.1:8100';
const session=process.env.NXZENAI_TEST_SESSION;
const csrf=process.env.NXZENAI_TEST_CSRF;
const evidence=process.env.NXZENAI_TEST_EVIDENCE||'/tmp/nxzenai-unified-browser';
if(!session||!csrf) throw Error('Disposable platform session and CSRF values are required');
fs.mkdirSync(evidence,{recursive:true});
const browser=await chromium.launch({headless:true});
let checks=0;const errors=[];
for(const viewport of [{name:'desktop',width:1440,height:960},{name:'tablet',width:820,height:1180}]){
 const context=await browser.newContext({viewport:{width:viewport.width,height:viewport.height}});
 await context.addCookies([{name:'nxzenai_platform_session',value:session,url:base,httpOnly:true,sameSite:'Lax'},{name:'nxzenai_csrf',value:csrf,url:base,sameSite:'Strict'}]);
 const page=await context.newPage();page.on('pageerror',e=>errors.push(`page:${e.message}`));page.on('console',m=>{if(m.type()==='error')errors.push(`console:${m.text()}`)});page.on('response',r=>{if(r.status()>=400)errors.push(`http:${r.status()}:${r.url()}`)});
 let response=await page.goto(base+'/',{waitUntil:'networkidle'});if(response.status()!==200)throw Error(`dashboard ${response.status()}`);checks++;
 if((await page.locator('article.card').count())!==6)throw Error('dashboard does not show six authorized modules');checks++;
 await page.screenshot({path:path.join(evidence,`dashboard-${viewport.name}.png`),fullPage:true});
 response=await page.goto(base+'/admin/',{waitUntil:'networkidle'});if(response.status()!==200||!(await page.locator('h1').textContent()).includes('Administration'))throw Error('administration console unavailable');checks++;
 for(const product of ['docflow','copilot','inventory','quality','maintenance','energy']){
  response=await page.goto(`${base}/${product}/`,{waitUntil:'networkidle'});if(response.status()!==200)throw Error(`${product} ${response.status()}`);checks++;
  if(page.url().includes(':8101')||page.url().includes(':8102')||page.url().includes(':8103')||page.url().includes(':8104')||page.url().includes(':8106')||page.url().includes(':8107'))throw Error(`${product} escaped gateway origin`);checks++;
  if(viewport.name==='desktop')await page.screenshot({path:path.join(evidence,`${product}-desktop.png`),fullPage:true});
 }
 for(const disabled of ['knowledge-assistant','training-hub']){response=await context.request.get(`${base}/${disabled}/`);if(response.status()!==404)throw Error(`${disabled} unexpectedly exposed`);checks++;}
 await context.close();
}
await browser.close();
if(errors.length)throw Error(`Browser errors: ${errors.join(' | ')}`);
console.log(JSON.stringify({checks,evidence,errors},null,2));
