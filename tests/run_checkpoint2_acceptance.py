"""Disposable real-browser acceptance for Checkpoint 2 modules."""
import json,os,secrets,shutil,subprocess,sys,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1];PORTS={'predictive-maintenance':8516,'energy-intelligence':8517,'training-hub':8518}
def main():
 evidence=ROOT/'checkpoint2-evidence'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');evidence.mkdir(parents=True,mode=0o700)
 with tempfile.TemporaryDirectory(prefix='nx-checkpoint2-') as raw:
  temp=Path(raw);suite=temp/'suite';shutil.copytree(ROOT,suite,ignore=shutil.ignore_patterns('*.db','*.sqlite*','.local_admin_credentials','.venv','node_modules','__pycache__','.pytest_cache','.logs','dist','acceptance-evidence','checkpoint-evidence','checkpoint2-evidence','.git','*.pyc'))
  (temp/'sensor.csv').write_text('timestamp,sensor,value,unit\n'+''.join(f'2026-01-01T00:{i:02d}:00+00:00,vibration,{v},mm/s\n' for i,v in enumerate([10,10.1,9.9,10.05,9.95,10,30])))
  (temp/'energy.csv').write_text('timestamp,value,unit,demand_kw,production_units\n'+''.join(f'2026-01-01T{h:02d}:00:00+00:00,{v},kWh,,100\n' for h,v in zip([0,1,2,3,4,5,7],[100,110,120,130,140,150,200])))
  admin=secrets.token_urlsafe(24);trainer=secrets.token_urlsafe(24);learner=secrets.token_urlsafe(24);uploader=secrets.token_urlsafe(24);env={**os.environ,'NXZENAI_ADMIN_PASSWORD':admin};processes=[]
  try:
   for name,port in PORTS.items():processes.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],cwd=suite/name,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
   for port in PORTS.values():
    for _ in range(100):
     try:
      if httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=1).status_code==200:break
     except httpx.RequestError:pass
     time.sleep(.2)
    else:raise RuntimeError(f'port {port} failed')
   config=temp/'config.json';config.write_text(json.dumps({'evidence':str(evidence),'ports':PORTS,'admin':admin,'trainer':trainer,'learner':learner,'uploader':uploader,'sensor':str(temp/'sensor.csv'),'energy':str(temp/'energy.csv')}));os.chmod(config,0o600)
   run=subprocess.run(['node',str(ROOT/'tests/live_checkpoint2_acceptance.mjs')],cwd=ROOT,env={**os.environ,'NXZENAI_CHECKPOINT2_CONFIG':str(config)})
   if run.returncode:raise SystemExit(run.returncode)
   print(json.dumps({'status':'PASS','evidence':str(evidence)},indent=2))
  finally:
   for p in processes:p.terminate()
   for p in processes:
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:p.kill()
if __name__=='__main__':main()
