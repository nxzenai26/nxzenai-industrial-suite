import {chromium} from 'playwright';
import {createHash} from 'node:crypto';
import {readFile} from 'node:fs/promises';

const base=process.env.NXZENAI_TEST_BASE;
const root=new URL('../',import.meta.url);
const checks=[];
const expect=(value,name,detail='')=>{if(!value)throw Error(`${name}: ${detail}`);checks.push(name)};
const json=async response=>{const body=await response.text();if(!response.ok())throw Error(`${response.status()} ${response.url()} ${body}`);return JSON.parse(body)};
const file=async(relative,mimeType)=>({name:relative.split('/').at(-1),mimeType,buffer:await readFile(new URL(relative,root))});
async function identity(browser,prefix){
 const role=prefix.toUpperCase(),context=await browser.newContext({viewport:{width:1440,height:960}}),page=await context.newPage(),email=prefix==='admin'?process.env.NXZENAI_TEST_EMAIL:process.env[`NXZENAI_TEST_${role}_EMAIL`],password=prefix==='admin'?process.env.NXZENAI_TEST_PASSWORD:process.env[`NXZENAI_TEST_${role}_PASSWORD`];
 await page.goto(base+'/login');await page.getByLabel('Email').fill(email);await page.getByLabel('Password').fill(password);await Promise.all([page.waitForURL(base+'/'),page.getByRole('button',{name:'Sign in'}).click()]);
 return {context,page,request:context.request};
}
const headers={Origin:base};
const browser=await chromium.launch({headless:true});
try{
 const admin=await identity(browser,'admin'),operator=await identity(browser,'operator'),reviewer=await identity(browser,'reviewer'),viewer=await identity(browser,'viewer'),manager=await identity(browser,'manager'),outsider=await identity(browser,'outsider');
 expect((await operator.page.goto(base+'/docflow/')).status()===200,'Single-origin operator navigation');

 const poFile=await file('docflow/samples/purchase_order.txt','text/plain'),grnFile=await file('docflow/samples/goods_receipt.txt','text/plain'),invoiceFile=await file('docflow/samples/invoice_good.txt','text/plain'),mismatchFile=await file('docflow/samples/invoice_mismatch.txt','text/plain');
 const po=await json(await operator.request.post(base+'/docflow/api/documents/upload',{headers,multipart:{file:poFile}}));
 expect((await reviewer.request.post(base+`/docflow/api/documents/${po.id}/review`,{headers,data:{status:'approved',note:'Independent synthetic PO review'}})).ok(),'DocFlow independent PO approval');
 const grn=await json(await operator.request.post(base+'/docflow/api/documents/upload',{headers,multipart:{file:grnFile}}));
 expect((await reviewer.request.post(base+`/docflow/api/documents/${grn.id}/review`,{headers,data:{status:'approved',note:'Independent synthetic receipt review'}})).ok(),'DocFlow independent GRN approval');
 const invoice=await json(await operator.request.post(base+'/docflow/api/documents/upload',{headers,multipart:{file:invoiceFile}}));
 const match=await json(await operator.request.get(base+`/docflow/api/documents/${invoice.id}/match`));expect(match.result==='matched','DocFlow three-way match');
 expect((await reviewer.request.post(base+`/docflow/api/documents/${invoice.id}/review`,{headers,data:{status:'approved',note:'Independent matched invoice review'}})).ok(),'DocFlow independent invoice approval');
 const mismatch=await json(await operator.request.post(base+'/docflow/api/documents/upload',{headers,multipart:{file:mismatchFile}})),mismatchResult=await json(await operator.request.get(base+`/docflow/api/documents/${mismatch.id}/match`));expect(mismatchResult.result==='mismatch','DocFlow price exception');
 const original=await operator.request.get(base+`/docflow/api/documents/${invoice.id}/original`),originalBytes=await original.body();expect(original.ok()&&createHash('sha256').update(originalBytes).digest('hex')===createHash('sha256').update(invoiceFile.buffer).digest('hex'),'DocFlow original byte integrity');
 const docExport=await operator.request.get(base+'/docflow/api/export.csv');expect(docExport.ok()&&/attachment/.test(docExport.headers()['content-disposition']||''),'DocFlow gateway export headers');

 const production=await file('industrial-copilot/samples/production.csv','text/csv'),batch=await json(await operator.request.post(base+'/copilot/api/production/upload',{headers,multipart:{file:production}}));
 const source=await operator.request.get(base+`/copilot/api/batches/${batch.batch_id}/source`);expect(source.ok()&&Buffer.compare(await source.body(),production.buffer)===0,'Copilot upload and source download integrity');
 const copilotExport=await operator.request.get(base+'/copilot/api/report/export.csv');expect(copilotExport.ok()&&(await copilotExport.text()).includes('oee_pct'),'Copilot gateway report export');

 const material=await json(await operator.request.post(base+'/inventory/api/materials',{headers,data:{sku:'DEMO-BRG-10',name:'Synthetic bearing assembly',category:'Components',unit:'pcs',unit_cost:100,supplier:'Sri City Components Ltd',lead_days:7,safety_stock:10,min_order:5,location:'Synthetic Bay'}}));
 await json(await operator.request.post(base+'/inventory/api/movements',{headers,data:{sku_id:material.id,kind:'opening',qty:80,reference:'DEMO-OPEN-001'}}));
 const requisition=await json(await operator.request.post(base+'/inventory/api/requisitions',{headers,data:{sku_id:material.id,qty:25,reason:'Synthetic replenishment demonstration'}}));
 expect((await operator.request.post(base+`/inventory/api/requisitions/${requisition.id}/decision`,{headers,data:{decision:'approved',note:'Self approval attempt'}})).status()===403,'Inventory operator approval blocked at gateway');
 expect((await viewer.request.post(base+`/inventory/api/requisitions/${requisition.id}/decision`,{headers,data:{decision:'approved',note:'Viewer attempt'}})).status()===403,'Inventory viewer approval blocked at gateway');
 expect((await reviewer.request.post(base+`/inventory/api/requisitions/${requisition.id}/decision`,{headers,data:{decision:'approved',note:'Independent synthetic requisition review'}})).ok(),'Inventory Reviewer approval through gateway');
 const overview=await json(await reviewer.request.get(base+'/inventory/api/overview')),approved=overview.requisitions.find(x=>x.id===requisition.id);expect(approved?.status==='approved'&&approved.reviewed_by&&approved.reviewed_by!==approved.created_by,'Inventory approval identity and persistence');
 const inventoryAudit=await json(await reviewer.request.get(base+'/inventory/api/audit'));expect(inventoryAudit.some(x=>x.entity==='requisition'&&x.entity_id===requisition.id&&x.actor===approved.reviewed_by),'Inventory approval audit history');
 const managerRequest=await json(await operator.request.post(base+'/inventory/api/requisitions',{headers,data:{sku_id:material.id,qty:10,reason:'Synthetic manager approval demonstration',allow_overlap:true}}));expect((await manager.request.post(base+`/inventory/api/requisitions/${managerRequest.id}/decision`,{headers,data:{decision:'approved',note:'Independent manager approval'}})).ok(),'Inventory Manager approval through gateway');
 const selfRequest=await json(await admin.request.post(base+'/inventory/api/requisitions',{headers,data:{sku_id:material.id,qty:5,reason:'Synthetic self approval negative case',allow_overlap:true}}));expect((await admin.request.post(base+`/inventory/api/requisitions/${selfRequest.id}/decision`,{headers,data:{decision:'approved',note:'Must be rejected as self approval'}})).status()===403,'Inventory backend self-approval rejected through gateway');
 expect((await outsider.request.get(base+'/inventory/api/overview')).status()===401,'Cross-organization product access rejected');

 const reference=await file('synthetic-demo/quality-reference.png','image/png'),candidate=await file('synthetic-demo/quality-inspection.png','image/png');
 const referenceRow=await json(await operator.request.post(base+'/quality/api/inspections',{headers,multipart:{image:reference,product:'Synthetic Bearing',batch:'REFERENCE-01',line:'Demo Line'}}));
 const inspected=await json(await operator.request.post(base+'/quality/api/inspections',{headers,multipart:{image:candidate,product:'Synthetic Bearing',batch:'BATCH-01',line:'Demo Line',reference_id:String(referenceRow.id)}}));
 expect((await reviewer.request.post(base+`/quality/api/inspections/${inspected.id}/review`,{headers,data:{decision:'accepted',note:'Independent synthetic visual review'}})).ok(),'QualityVision independent review');
 const qualityImage=await operator.request.get(base+`/quality/api/inspections/${inspected.id}/image`);expect(qualityImage.ok()&&Buffer.compare(await qualityImage.body(),candidate.buffer)===0,'QualityVision evidence download integrity');

 const equipment=await json(await operator.request.post(base+'/maintenance/api/equipment',{headers,data:{identifier:'DEMO-PUMP-01',type:'Centrifugal pump',site:'Synthetic Plant',line:'Utility A',metadata:{synthetic:true},sensors:[{name:'vibration',unit:'mm/s',min_value:0,max_value:50,warning_z:3,critical_z:5}]}}));
 const sensor=await file('synthetic-demo/predictive-maintenance-readings.csv','text/csv'),imported=await json(await operator.request.post(base+`/maintenance/api/equipment/${equipment.id}/readings/import`,{headers,multipart:{file:sensor}}));expect(imported.alerts_created===1,'Maintenance detector-v2 event through gateway');
 const alerts=await json(await reviewer.request.get(base+'/maintenance/api/alerts'));expect(alerts.length===1&&alerts[0].severity==='critical','Maintenance alert evidence');
 expect((await reviewer.request.post(base+`/maintenance/api/alerts/${alerts[0].id}/acknowledge`,{headers})).ok(),'Maintenance alert acknowledgement');
 const order=await json(await operator.request.post(base+'/maintenance/api/work-orders',{headers,data:{alert_id:alerts[0].id,equipment_id:equipment.id,title:'Inspect synthetic vibration event',assignee:'Demo technician',notes:'Evidence-backed synthetic work order'}}));
 expect((await operator.request.post(base+`/maintenance/api/work-orders/${order.id}/update`,{headers,data:{status:'closed',assignee:'Demo technician',note:'Synthetic inspection completed and recovery confirmed'}})).ok(),'Maintenance work-order closure');
 const maintenanceExport=await operator.request.get(base+'/maintenance/api/export.csv');expect(maintenanceExport.ok()&&(await maintenanceExport.text()).includes('seasonal-persistent-z/2.0'),'Maintenance gateway export');

 const meter=await json(await operator.request.post(base+'/energy/api/meters',{headers,data:{identifier:'DEMO-METER-01',facility:'Synthetic Plant',reading_type:'cumulative',energy_unit:'kWh',demand_unit:'kW',expected_interval_min:60,tariff_per_kwh:8.5}}));
 const energy=await file('synthetic-demo/energy-readings.csv','text/csv'),energyImport=await json(await operator.request.post(base+`/energy/api/meters/${meter.id}/readings/import`,{headers,multipart:{file:energy}}));expect(energyImport.missing_intervals===1&&energyImport.anomalies===1,'Energy missing interval and anomaly analysis');
 const meterDetail=await json(await operator.request.get(base+`/energy/api/meters/${meter.id}`));expect(meterDetail.readings.reduce((n,x)=>n+(x.consumption_kwh||0),0)===100,'Energy consumption arithmetic');
 const energyAlerts=await json(await reviewer.request.get(base+'/energy/api/alerts'));expect(energyAlerts[0].incident_id&&energyAlerts[0].incident_size>=1,'Energy incident grouping');
 await json(await reviewer.request.post(base+`/energy/api/alerts/${energyAlerts[0].id}/review`,{headers}));const action=await json(await operator.request.post(base+'/energy/api/actions',{headers,data:{meter_id:meter.id,alert_id:energyAlerts[0].id,title:'Investigate synthetic interval anomaly',owner:'Demo energy lead',note:'Evidence-backed observation; no savings claim'}}));
 await json(await operator.request.post(base+`/energy/api/actions/${action.id}/close`,{headers}));const actions=await json(await operator.request.get(base+'/energy/api/actions'));expect(actions[0].status==='closed','Energy action persistence');
 const energyExport=await operator.request.get(base+'/energy/api/export.csv');expect(energyExport.ok()&&/attachment/.test(energyExport.headers()['content-disposition']||''),'Energy gateway report export');

 const invalidOrigin=await operator.request.post(base+'/inventory/api/materials',{headers:{Origin:'https://invalid.example'},data:{}});expect(invalidOrigin.status()===403,'Gateway invalid-origin rejection');
 const csrfMissing=await admin.request.post(base+'/api/admin/invitations',{data:{email:'csrf-check@nxzenai.invalid',organization_id:'nxzenai',role:'viewer',products:['docflow'],expiry_hours:1}});expect(csrfMissing.status()===403,'Platform CSRF rejection');
 for(const item of [admin,operator,reviewer,viewer,manager,outsider])await item.context.close();
 console.log(JSON.stringify({status:'PASS',checks:checks.length,names:checks},null,2));
}finally{await browser.close()}
