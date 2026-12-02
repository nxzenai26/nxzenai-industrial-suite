import { chromium } from 'playwright';
import fs from 'node:fs';
import path from 'node:path';
const base=process.env.NXZENAI_TEST_BASE||'http://127.0.0.1:8100';
const email=process.env.NXZENAI_TEST_EMAIL;
const password=process.env.NXZENAI_TEST_PASSWORD;
const evidence=process.env.NXZENAI_TEST_EVIDENCE||'/tmp/nxzenai-unified-browser';
if(!email||!password) throw Error('Disposable local-auth credentials are required');
fs.mkdirSync(evidence,{recursive:true});
const browser=await chromium.launch({headless:true});
let checks=0;const errors=[];
for(const viewport of [{name:'desktop',width:1440,height:960},{name:'tablet',width:768,height:1024}]){
 const context=await browser.newContext({viewport:{width:viewport.width,height:viewport.height}});
 const page=await context.newPage();page.on('pageerror',e=>errors.push(`page:${e.message}`));page.on('console',m=>{if(m.type()==='error')errors.push(`console:${m.text()}`)});page.on('response',r=>{if(r.status()>=400)errors.push(`http:${r.status()}:${r.url()}`)});
 let response=await page.goto(base+'/login',{waitUntil:'networkidle'});if(response.status()!==200)throw Error(`login ${response.status()}`);await page.screenshot({path:path.join(evidence,`login-${viewport.name}.png`),fullPage:true});checks++;
 response=await page.goto(base+'/register',{waitUntil:'networkidle'});if(response.status()!==200||!(await page.getByRole('heading',{name:'Create your local account'}).isVisible()))throw Error('registration page unavailable');await page.screenshot({path:path.join(evidence,`registration-${viewport.name}.png`),fullPage:true});checks++;
 response=await page.goto(base+'/bootstrap',{waitUntil:'networkidle'});if(response.status()!==200||!(await page.getByRole('heading',{name:'Provision Super Administrator'}).isVisible()))throw Error('bootstrap page unavailable');await page.screenshot({path:path.join(evidence,`bootstrap-${viewport.name}.png`),fullPage:true});checks++;
 await page.goto(base+'/login',{waitUntil:'networkidle'});await page.getByLabel('Email').fill(email);await page.getByLabel('Password').fill(password);await Promise.all([page.waitForURL(base+'/'),page.getByRole('button',{name:'Sign in'}).click()]);checks++;
 response=await page.waitForLoadState('networkidle').then(()=>page);if(!page.url().endsWith('/'))throw Error('local login did not reach dashboard');checks++;
 if((await page.locator('article.card').count())!==6)throw Error('dashboard does not show six authorized modules');checks++;
 await page.screenshot({path:path.join(evidence,`dashboard-${viewport.name}.png`),fullPage:true});
 response=await page.goto(base+'/team/',{waitUntil:'networkidle'});if(response.status()!==200||!page.url().endsWith('/admin/team')||!(await page.locator('h1').textContent()).includes('Team Access'))throw Error('team access console unavailable');checks++;
 const teamNav=page.locator('.nx-shell-nav a',{hasText:'Team Access'});const teamNavCount=await teamNav.count();if(teamNavCount!==1)throw Error(`role-aware Team Access navigation unavailable (${teamNavCount})`);if(viewport.name==='tablet'){await page.locator('[data-nx-menu]').click();if(!(await teamNav.isVisible()))throw Error('responsive Team Access navigation unavailable');await page.locator('[data-nx-overlay]').click()}checks++;
 if(await page.locator('#memberRows tr').count()<1)throw Error('team member list unavailable');checks++;
 if(viewport.name==='desktop'){
  await page.getByRole('button',{name:'Invite',exact:true}).click();await page.locator('#inviteForm input[name=email]').fill('browser-invite@example.com');await page.locator('#inviteForm button').click();await page.locator('#inviteLink').waitFor({state:'visible'});if(!(await page.locator('#inviteLink').inputValue()).includes('/register?invite='))throw Error('secure invitation URL unavailable');checks++;
  page.once('dialog',d=>d.accept());await page.locator('#invitationRows button',{hasText:'Revoke'}).first().click();await page.getByText('Revoked',{exact:true}).waitFor();checks++;await page.getByRole('button',{name:'Members',exact:true}).click();
 }
 await page.reload({waitUntil:'networkidle'});if(await page.locator('#memberRows tr').count()<1)throw Error('team page did not survive refresh');checks++;
 await page.screenshot({path:path.join(evidence,`team-access-${viewport.name}.png`),fullPage:true});
 for(const product of ['docflow','copilot','inventory','quality','maintenance','energy']){
  response=await page.goto(`${base}/${product}/`,{waitUntil:'networkidle'});if(response.status()!==200)throw Error(`${product} ${response.status()}`);checks++;
  if(page.url().includes(':8101')||page.url().includes(':8102')||page.url().includes(':8103')||page.url().includes(':8104')||page.url().includes(':8106')||page.url().includes(':8107'))throw Error(`${product} escaped gateway origin`);checks++;
  if(await page.locator('.nx-suite-shell').count()!==1||await page.locator('.nx-brand img').count()!==1)throw Error(`${product} missing shared branded suite shell`);checks++;
  if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+2))throw Error(`${product} has page-level horizontal overflow`);checks++;
  await page.screenshot({path:path.join(evidence,`${product}-${viewport.name}.png`),fullPage:true});
 }
 for(const disabled of ['knowledge-assistant','training-hub']){response=await context.request.get(`${base}/${disabled}/`);if(response.status()!==404)throw Error(`${disabled} unexpectedly exposed`);checks++;}
 await context.close();
}
for(const viewport of [{name:'laptop',width:1280,height:800},{name:'mobile',width:390,height:844}]){
 const context=await browser.newContext({viewport});const page=await context.newPage();page.on('pageerror',e=>errors.push(`page:${viewport.name}:${e.message}`));
 await page.goto(base+'/login',{waitUntil:'networkidle'});await page.getByLabel('Email').fill(email);await page.getByLabel('Password').fill(password);await Promise.all([page.waitForURL(base+'/'),page.getByRole('button',{name:'Sign in'}).click()]);checks++;
 for(const route of ['/','/team/','/docflow/','/copilot/','/inventory/','/quality/','/maintenance/','/energy/']){await page.goto(base+route,{waitUntil:'networkidle'});if(await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+2)){const offenders=await page.evaluate(()=>[...document.querySelectorAll('body *')].filter(x=>x.getBoundingClientRect().right>document.documentElement.clientWidth+2).slice(0,8).map(x=>`${x.tagName}.${x.className}:${Math.round(x.getBoundingClientRect().width)}@${Math.round(x.getBoundingClientRect().right)}`));throw Error(`${viewport.name} ${route} has page-level horizontal overflow: ${offenders.join(', ')}`)}checks++;}
 await context.close();
}
await browser.close();
if(errors.length)throw Error(`Browser errors: ${errors.join(' | ')}`);
console.log(JSON.stringify({checks,evidence,errors},null,2));
