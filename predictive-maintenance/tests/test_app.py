import importlib,json,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from fastapi.testclient import TestClient
PASSWORD='SecureTestPassword!123'
def setup(tmp,monkeypatch):
 monkeypatch.setenv('APP_DB',str(tmp/'m.db'));monkeypatch.setenv('APP_CREDENTIAL_FILE',str(tmp/'cred'));monkeypatch.setenv('NXZENAI_ADMIN_PASSWORD',PASSWORD);monkeypatch.setenv('NXZENAI_INTEGRATION_KEY','maintenance-test-integration-key-12345');sys.path.insert(0,str(Path(__file__).parents[1]));sys.modules.pop('app',None);m=importlib.import_module('app');c=TestClient(m.app);assert c.post('/api/auth/login',json={'username':'admin','password':PASSWORD}).status_code==200;return m,c
def csv(values):
 start=datetime(2026,1,1,tzinfo=timezone.utc)
 return ('timestamp,sensor,value,unit\n'+''.join(f'{(start+timedelta(hours=i)).isoformat()},vibration,{v},mm/s\n' for i,v in enumerate(values))).encode()
def test_analysis_alert_workflow_export_restart(tmp_path,monkeypatch):
 m,c=setup(tmp_path,monkeypatch);payload={'identifier':'PUMP-01','type':'Pump','site':'Synthetic Plant','line':'A','metadata':{'synthetic':True},'sensors':[{'name':'vibration','unit':'mm/s','min_value':0,'max_value':50,'warning_z':3,'critical_z':5}]};eq=c.post('/api/equipment',json=payload);assert eq.status_code==200;eid=eq.json()['id']
 values=[10+(i%5)*.01 for i in range(24*8)]+[30,30,30]
 result=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('sensor.csv',csv(values),'text/csv')});assert result.status_code==200 and result.json()['alerts_created']==1
 detail=c.get(f'/api/equipment/{eid}').json();assert [x['timestamp'] for x in detail['readings']]==sorted(x['timestamp'] for x in detail['readings']);assert detail['readings'][-1]['severity']=='critical' and 'seasonal median' in detail['readings'][-1]['evidence']
 alert=c.get('/api/alerts').json()[0];assert c.post(f"/api/alerts/{alert['id']}/acknowledge").status_code==200
 wo=c.post('/api/work-orders',json={'alert_id':alert['id'],'equipment_id':eid,'title':'Inspect vibration','assignee':'Technician','notes':'Synthetic anomaly'});assert wo.status_code==200;wid=wo.json()['id'];assert c.post(f'/api/work-orders/{wid}/update',json={'status':'closed','assignee':'Technician','note':'Inspection complete'}).status_code==200;assert len(c.get(f'/api/work-orders/{wid}/history').json())==2
 contract=c.get('/api/integration/v1/work-orders',headers={'X-NxZenAI-Integration-Key':'maintenance-test-integration-key-12345'});assert contract.status_code==200 and contract.json()['work_orders'][0]['id']==wid
 assert c.get('/api/integration/v1/work-orders').status_code==401
 export=c.get('/api/export.csv');assert export.status_code==200 and 'seasonal-persistent-z/2.0' in export.text
 restarted=TestClient(importlib.reload(m).app);assert restarted.post('/api/auth/login',json={'username':'admin','password':PASSWORD}).status_code==200;assert restarted.get('/api/alerts').json()[0]['status']=='acknowledged';assert restarted.get('/api/work-orders').json()[0]['status']=='closed'
def test_invalid_duplicate_and_authorization(tmp_path,monkeypatch):
 m,c=setup(tmp_path,monkeypatch);eid=c.post('/api/equipment',json={'identifier':'M-1','type':'Motor','site':'Plant','line':'1','sensors':[{'name':'temp','unit':'C','min_value':0,'max_value':100,'warning_z':3,'critical_z':5}]}).json()['id']
 assert c.post(f'/api/equipment/{eid}/readings/import',files={'file':('bad.csv',b'timestamp,sensor,value,unit\n2026-01-01T00:00:00+00:00,temp,nan,C\n','text/csv')}).status_code==422
 good=b'timestamp,sensor,value,unit\n2026-01-01T00:00:00+00:00,temp,20,C\n';assert c.post(f'/api/equipment/{eid}/readings/import',files={'file':('x.csv',good,'text/csv')}).status_code==200;replay=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('x.csv',good,'text/csv')});assert replay.status_code==200 and replay.json()['idempotent_replay'] is True;assert len(c.get(f'/api/equipment/{eid}').json()['readings'])==1
 assert c.post('/api/auth/users',json={'username':'uploader','password':'UploaderPassword!123','role':'uploader'}).status_code==200;u=TestClient(m.app);u.post('/api/auth/login',json={'username':'uploader','password':'UploaderPassword!123'});assert u.post('/api/alerts/1/acknowledge').status_code==403;assert u.post('/api/work-orders',json={'equipment_id':eid,'title':'Unauthorized','assignee':'Nobody'}).status_code==403

def test_sensor_aliases_and_configured_ranges(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);eid=c.post('/api/equipment',json={'identifier':'PRESS-202','type':'Hydraulic press','site':'Synthetic site','line':'Line 2','metadata':{'synthetic':True},'sensors':[{'name':'pressure','aliases':['hydraulic_pressure_bar'],'unit':'bar','min_value':100,'max_value':180,'warning_z':3,'critical_z':5}]}).json()['id']
 valid=b'timestamp,sensor,value,unit\n2026-01-01T00:00:00+00:00,hydraulic_pressure_bar,115,bar\n2026-01-01T01:00:00+00:00,pressure,163,bar\n'
 imported=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('pressure.csv',valid,'text/csv')});assert imported.status_code==200 and imported.json()['inserted']==2,imported.text
 sensor=c.get(f'/api/equipment/{eid}').json()['sensors'][0];assert 'hydraulic_pressure_bar' in sensor['aliases_json'] and sensor['min_value']==100 and sensor['max_value']==180
 rejected=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('bad.csv',b'timestamp,sensor,value,unit\n2026-01-02T00:00:00+00:00,pressure,181,bar\n','text/csv')});assert rejected.status_code==422 and 'configured realistic range' in rejected.text

def test_repository_demo_fixture_matches_detector_v2_event_and_recovery(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);root=Path(__file__).parents[2];expected=json.loads((root/'synthetic-demo'/'predictive-maintenance-expected.json').read_text());fixture=(root/'synthetic-demo'/'predictive-maintenance-readings.csv').read_bytes()
 eid=c.post('/api/equipment',json={'identifier':expected['equipment_identifier'],'type':'Pump','site':'Synthetic Plant','line':'A','metadata':{'synthetic':True},'sensors':[{'name':expected['sensor'],'unit':expected['unit'],'min_value':0,'max_value':50,'warning_z':3,'critical_z':5}]}).json()['id']
 imported=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('predictive-maintenance-readings.csv',fixture,'text/csv')});assert imported.status_code==200,imported.text;assert imported.json()['alerts_created']==expected['expected_alerts']
 alerts=c.get('/api/alerts').json();assert len(alerts)==1 and alerts[0]['severity']==expected['expected_anomaly_window']['severity']
 readings=c.get(f'/api/equipment/{eid}').json()['readings'];assert readings[-2]['timestamp']==expected['recovery_starts'] and readings[-2]['severity']=='normal';assert readings[-1]['severity']=='normal'

def test_operating_mode_and_load_context_are_preserved(tmp_path,monkeypatch):
 _,c=setup(tmp_path,monkeypatch);eid=c.post('/api/equipment',json={'identifier':'CTX-1','type':'Motor','site':'Pilot','line':'1','sensors':[{'name':'current','unit':'A','min_value':0,'max_value':100,'warning_z':3,'critical_z':5}]}).json()['id']
 rows=['timestamp,sensor,value,unit,operating_mode,load']
 start=datetime(2026,1,1,tzinfo=timezone.utc)
 for day in range(8):rows.append(f'{(start+timedelta(days=day)).isoformat()},current,{20+day/100},A,loaded,80')
 imported=c.post(f'/api/equipment/{eid}/readings/import',files={'file':('context.csv',('\n'.join(rows)+'\n').encode(),'text/csv')});assert imported.status_code==200,imported.text
 reading=c.get(f'/api/equipment/{eid}').json()['readings'][-1];assert reading['operating_mode']=='loaded' and reading['load_value']==80 and 'mode=loaded' in reading['evidence']
