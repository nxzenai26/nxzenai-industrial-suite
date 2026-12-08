import importlib,sys
from pathlib import Path
from fastapi.testclient import TestClient
PASSWORD='SecureTestPassword!123'
def setup(tmp,monkeypatch):
 monkeypatch.setenv('APP_DB',str(tmp/'e.db'));monkeypatch.setenv('APP_CREDENTIAL_FILE',str(tmp/'cred'));monkeypatch.setenv('NXZENAI_ADMIN_PASSWORD',PASSWORD);monkeypatch.setenv('NXZENAI_INTEGRATION_KEY','energy-test-integration-key-123456789');sys.path.insert(0,str(Path(__file__).parents[1]));sys.modules.pop('app',None);m=importlib.import_module('app');c=TestClient(m.app);c.post('/api/auth/login',json={'username':'admin','password':PASSWORD});return m,c
def data(values,hours=None):
 hours=hours or list(range(len(values)));return ('timestamp,value,unit,demand_kw,production_units\n'+''.join(f'2026-01-01T{h:02d}:00:00+00:00,{v},kWh,,100\n' for h,v in zip(hours,values))).encode()
def test_cumulative_cost_anomaly_reset_missing_export_restart(tmp_path,monkeypatch):
 m,c=setup(tmp_path,monkeypatch);meter=c.post('/api/meters',json={'identifier':'MAIN-1','facility':'Synthetic Plant','reading_type':'cumulative','energy_unit':'kWh','demand_unit':'kW','expected_interval_min':60,'tariff_per_kwh':8.5});assert meter.status_code==200;mid=meter.json()['id']
 imported=c.post(f'/api/meters/{mid}/readings/import',files={'file':('energy.csv',data([100,110,120,130,140,150,200],[0,1,2,3,4,5,7]),'text/csv')});assert imported.status_code==200;out=imported.json();assert out['missing_intervals']==1 and out['anomalies']==1
 detail=c.get(f'/api/meters/{mid}').json();assert sum(x['consumption_kwh'] or 0 for x in detail['readings'])==100;assert sum(x['cost_estimate'] or 0 for x in detail['readings'])==850;assert max(x['demand_kw'] or 0 for x in detail['readings'])==25;assert detail['daily'][0]['intensity_kwh_per_unit'] is not None;assert detail['weekly'] and detail['monthly']
 reset=c.post(f'/api/meters/{mid}/readings/import',files={'file':('reset.csv',data([5],[8]),'text/csv')});assert reset.status_code==200 and reset.json()['resets']==1;assert c.get('/api/alerts').json()[0]['message'].find('negative cumulative delta')>=0
 before=c.get(f'/api/meters/{mid}').json();backfill=c.post(f'/api/meters/{mid}/readings/import',files={'file':('backfill.csv',data([175],[6]),'text/csv')});assert backfill.status_code==409 and 'backfill' in backfill.text.lower()
 after=c.get(f'/api/meters/{mid}').json();assert after['readings']==before['readings'] and after['daily']==before['daily']
 alert=c.get('/api/alerts').json()[0];assert c.post(f"/api/alerts/{alert['id']}/review").status_code==200;action=c.post('/api/actions',json={'meter_id':mid,'alert_id':alert['id'],'title':'Verify meter reset','owner':'Energy manager','note':'Check physical register'});assert action.status_code==200;assert c.post(f"/api/actions/{action.json()['id']}/close").status_code==200
 assert 'cost_estimate' in c.get('/api/export.csv').text
 restarted=TestClient(importlib.reload(m).app);restarted.post('/api/auth/login',json={'username':'admin','password':PASSWORD});assert restarted.get('/api/meters').json()[0]['consumption_kwh']==100
def test_interval_units_duplicates_invalid_and_permissions(tmp_path,monkeypatch):
 m,c=setup(tmp_path,monkeypatch);mid=c.post('/api/meters',json={'identifier':'SUB-1','facility':'\t=HYPERLINK("bad")','reading_type':'interval','energy_unit':'kWh','demand_unit':'kW','expected_interval_min':30,'tariff_per_kwh':10}).json()['id']
 valid=b'timestamp,value,unit,demand_kw,production_units\n2026-01-01T00:00:00+00:00,5,kWh,12,100\n';assert c.post(f'/api/meters/{mid}/readings/import',files={'file':('x.csv',valid,'text/csv')}).status_code==200;assert c.get(f'/api/meters/{mid}').json()['readings'][0]['demand_kw']==12
 assert c.post(f'/api/meters/{mid}/readings/import',files={'file':('x.csv',valid,'text/csv')}).status_code==409
 bad=b'timestamp,value,unit\n2026-01-01T01:00:00+00:00,5,kW\n';assert c.post(f'/api/meters/{mid}/readings/import',files={'file':('bad.csv',bad,'text/csv')}).status_code==422
 neg=b'timestamp,value,unit\n2026-01-01T01:00:00+00:00,-1,kWh\n';assert c.post(f'/api/meters/{mid}/readings/import',files={'file':('bad.csv',neg,'text/csv')}).status_code==422
 assert list(__import__('csv').DictReader(__import__('io').StringIO(c.get('/api/export.csv').text)))[0]['facility'].startswith("'\t=")
 c.post('/api/auth/users',json={'username':'uploader','password':'UploaderPassword!123','role':'uploader'});u=TestClient(m.app);u.post('/api/auth/login',json={'username':'uploader','password':'UploaderPassword!123'});assert u.post('/api/alerts/1/review').status_code==403;assert u.post('/api/actions',json={'meter_id':mid,'title':'Not allowed','owner':'No','note':'Not allowed'}).status_code==403

def test_alert_incident_traceability_and_action_meter_binding(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);first=c.post('/api/meters',json={'identifier':'MTR-A','facility':'Synthetic','reading_type':'interval','expected_interval_min':60,'tariff_per_kwh':1}).json()['id'];second=c.post('/api/meters',json={'identifier':'MTR-B','facility':'Synthetic','reading_type':'interval','expected_interval_min':60,'tariff_per_kwh':1}).json()['id']
 rows=['timestamp,value,unit']+[f'2026-01-01T{hour:02d}:00:00+00:00,{10 if hour<5 else 30},kWh' for hour in range(7)]
 assert c.post(f'/api/meters/{first}/readings/import',files={'file':('energy.csv','\n'.join(rows)+'\n','text/csv')}).status_code==200
 alerts=c.get('/api/alerts').json();assert len(alerts)==2 and len({x['incident_id'] for x in alerts})==1 and all(x['incident_size']==2 for x in alerts)
 invalid=c.post('/api/actions',json={'meter_id':second,'alert_id':alerts[0]['id'],'title':'Review anomaly','owner':'Energy lead','note':'Synthetic evidence review'});assert invalid.status_code==422 and 'does not belong' in invalid.text

def test_time_of_use_demand_tax_provenance_and_adapter_contract(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);meter=c.post('/api/meters',json={'identifier':'TOU-1','facility':'Pilot Facility','reading_type':'interval','expected_interval_min':60,'tariff_per_kwh':8,'tariff_schedule':[{'start_hour':0,'end_hour':12,'rate_per_kwh':5},{'start_hour':12,'end_hour':24,'rate_per_kwh':10}],'demand_charge_per_kw':100,'tax_pct':18,'fixed_adjustment':50,'anomaly_multiplier':2});assert meter.status_code==200,meter.text;mid=meter.json()['id']
 rows=b'timestamp,value,unit,demand_kw,production_units,operating_mode\n2026-01-01T00:00:00+00:00,2,kWh,10,100,production\n2026-01-01T18:00:00+00:00,3,kWh,20,100,production\n';imported=c.post(f'/api/meters/{mid}/readings/import',files={'file':('tou.csv',rows,'text/csv')});assert imported.status_code==200,imported.text
 detail=c.get(f'/api/meters/{mid}').json();assert detail['billing_estimate']=={'energy_charge':40.0,'peak_demand_kw':20.0,'demand_charge':2000.0,'fixed_adjustment':50.0,'tax':376.2,'estimated_total':2466.2,'status':'estimate_only'}
 assert all(x['source_sha256'] and x['source_name']=='tou.csv' and x['operating_mode']=='production' for x in detail['readings'])
 contract=c.get('/api/integration/v1/meters',headers={'X-NxZenAI-Integration-Key':'energy-test-integration-key-123456789'});assert contract.status_code==200 and contract.json()['meters'][0]['identifier']=='TOU-1'
 assert c.get('/api/integration/v1/meters').status_code==401
