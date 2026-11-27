import { chromium } from 'playwright';
import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const config=JSON.parse(await readFile(process.env.NXZENAI_SEVEN_PRODUCT_BROWSER_CONFIG,'utf8'));
const products=[
  ['docflow','DocFlow','Procurement control center'],
  ['industrial-copilot','Industrial Copilot','Manufacturing operations center'],
  ['inventoryiq','InventoryIQ','Inventory command center'],
  ['qualityvision','QualityVision','Visual inspection workspace'],
  ['knowledge-assistant','Knowledge Assistant','Industrial knowledge workspace'],
  ['predictive-maintenance','Predictive Maintenance','Machine health dashboard'],
  ['energy-intelligence','Energy Intelligence','Energy operations dashboard'],
];
const result={checks:[],screenshots:[],consoleErrors:[],expectedLoginConsoleErrors:[],pageErrors:[],unexpectedHttpErrors:[]};
const browser=await chromium.launch({headless:true});
try{
  for(const [key,label,heading] of products){
    const base=`http://127.0.0.1:${config.ports[key]}`;
    const context=await browser.newContext({viewport:{width:1440,height:1000}});
    const page=await context.newPage();
    let expectingLoginFailure=false;
    page.on('console',message=>{if(message.type()==='error'){const target=expectingLoginFailure?result.expectedLoginConsoleErrors:result.consoleErrors;target.push(`${label}: ${message.text()}`)}});
    page.on('pageerror',error=>result.pageErrors.push(`${label}: ${error.message}`));
    page.on('response',response=>{if(response.status()>=400&&!response.url().endsWith('/api/auth/login'))result.unexpectedHttpErrors.push(`${label}: ${response.status()} ${response.url()}`)});
    await page.goto(base+'/login');
    await page.locator('[name=username]').fill('admin');
    await page.locator('[name=password]').fill('DeliberatelyWrongPassword!');
    expectingLoginFailure=true;
    const rejected=page.waitForResponse(response=>response.url().endsWith('/api/auth/login')&&response.status()===401);
    await page.getByRole('button',{name:'Sign in'}).click();
    await rejected;
    await page.waitForTimeout(100);
    expectingLoginFailure=false;
    result.checks.push(`${label}: rejected browser login returned 401`);
    await page.locator('[name=password]').fill(config.admin);
    await Promise.all([page.waitForURL(base+'/'),page.getByRole('button',{name:'Sign in'}).click()]);
    await page.getByRole('heading',{name:heading}).waitFor();
    result.checks.push(`${label}: isolated browser login and populated dashboard`);
    if(key==='docflow'){
      await page.locator('#docSearch').fill('INV-SC');
      await page.getByRole('button',{name:'View evidence'}).first().click();
      await page.getByRole('region',{name:'Document comparison'}).waitFor();
      result.checks.push('DocFlow: populated exception/evidence workflow navigated');
    }else if(key==='industrial-copilot'){
      await page.locator('#lineFilter').selectOption({label:'Line 2'});
      await page.locator('#rec tr').first().waitFor();
      result.checks.push('Industrial Copilot: populated line filter rendered records');
    }else if(key==='inventoryiq'){
      await page.locator('[data-tab="materials"]').click();
      await page.locator('#materialRows tr').first().waitFor();
      await page.locator('[data-tab="integrations"]').click();
      result.checks.push('InventoryIQ: material ledger and integration navigation rendered');
    }else if(key==='qualityvision'){
      await page.locator('#search').fill('BATCH-SC-202611');
      await page.getByRole('button',{name:'Review evidence'}).first().click();
      await page.locator('#detail img').waitFor();
      result.checks.push('QualityVision: populated inspection evidence navigated');
    }else if(key==='knowledge-assistant'){
      await page.locator('#search').fill('SOP');
      await page.locator('#rows tr').first().waitFor();
      result.checks.push('Knowledge Assistant: populated indexed library filtered');
    }else if(key==='predictive-maintenance'){
      await page.locator('#equipmentRows tr').first().waitFor();
      await page.locator('#alertRows').waitFor();
      result.checks.push('Predictive Maintenance: populated equipment and alert views rendered');
    }else if(key==='energy-intelligence'){
      await page.locator('#metersRows tr').first().waitFor();
      await page.locator('#alertList').waitFor();
      result.checks.push('Energy Intelligence: populated meter and anomaly views rendered');
    }
    const screenshot=path.join(config.evidence,`${key}-populated-desktop.png`);
    await page.screenshot({path:screenshot,fullPage:true});
    result.screenshots.push(screenshot);
    await context.close();
  }
}finally{await browser.close()}
result.status=result.consoleErrors.length||result.pageErrors.length||result.unexpectedHttpErrors.length?'FAIL':'PASS';
await writeFile(path.join(config.evidence,'browser-results.json'),JSON.stringify(result,null,2));
console.log(JSON.stringify({status:result.status,checks:result.checks.length,screenshots:result.screenshots.length,expectedLoginConsoleErrors:result.expectedLoginConsoleErrors.length,consoleErrors:result.consoleErrors.length,pageErrors:result.pageErrors.length,unexpectedHttpErrors:result.unexpectedHttpErrors.length}));
