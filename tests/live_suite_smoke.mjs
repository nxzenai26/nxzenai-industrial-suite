import { chromium } from 'playwright';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const config=JSON.parse(await readFile(process.env.NXZENAI_SUITE_SMOKE_CONFIG,'utf8'));
const result={checks:[],consoleErrors:[],screenshots:[]};
function check(value,name,detail=''){if(!value)throw Error(`${name}: ${detail}`);result.checks.push(name)}
function monitor(page,name){page.on('pageerror',e=>result.consoleErrors.push(`${name}: ${e.message}`));page.on('console',m=>{if(m.type()==='error')result.consoleErrors.push(`${name}: ${m.text()}`)})}
async function shot(page,name,viewport){await page.setViewportSize(viewport);check(!await page.evaluate(()=>document.documentElement.scrollWidth>document.documentElement.clientWidth+2),`${name} no overflow`);const file=path.join(config.evidence,`${name}.png`);await page.screenshot({path:file,fullPage:true});result.screenshots.push(file)}

const browser=await chromium.launch({headless:true});
try{
  const portalContext=await browser.newContext({viewport:{width:1440,height:1000}});
  const portal=await portalContext.newPage();monitor(portal,'Launchpad');
  await portal.goto(`http://127.0.0.1:${config.portal}`);
  await portal.getByText('8 of 8 product services available locally.').waitFor();
  check(await portal.locator('article.card').count()===8,'Launchpad lists eight products');
  check(await portal.getByText('Separate authentication is in use.').isVisible(),'Launchpad discloses separate authentication');
  await portal.keyboard.press('Tab');check(await portal.evaluate(()=>document.activeElement!==document.body),'Launchpad keyboard focus');
  await shot(portal,'launchpad-desktop',{width:1440,height:1000});
  await shot(portal,'launchpad-tablet',{width:768,height:1024});

  for(const [name,port] of Object.entries(config.ports)){
    const context=await browser.newContext({viewport:{width:1280,height:900}});
    const page=await context.newPage();monitor(page,name);
    const base=`http://127.0.0.1:${port}`;
    await page.goto(base+'/login');
    await page.locator('[name=username]').fill('admin');
    await page.locator('[name=password]').fill(config.password);
    await Promise.all([page.waitForURL(base+'/'),page.getByRole('button',{name:'Sign in'}).click()]);
    check((await page.title()).length>0,`${name} authenticates and renders`);
    const home=page.getByRole('link',{name:/Suite Home/i}).first();
    check(await home.count()===1,`${name} has application-switch link`);
    await page.keyboard.press('Tab');check(await page.evaluate(()=>document.activeElement!==document.body),`${name} keyboard focus`);
    await context.close();
  }
  check(result.consoleErrors.length===0,'No unexpected suite smoke console/page errors',result.consoleErrors.join(' | '));
  result.summary={status:'PASS',checks:result.checks.length,consoleErrors:result.consoleErrors.length};
  await writeFile(path.join(config.evidence,'results.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result.summary));
}catch(error){result.summary={status:'FAIL',error:error.message};await writeFile(path.join(config.evidence,'results.json'),JSON.stringify(result,null,2));throw error}
finally{await browser.close()}
