"""Start a disposable three-service suite and run real Playwright acceptance."""
import json, os, secrets, shutil, subprocess, sys, tempfile, time
from datetime import datetime, timezone
from pathlib import Path
import httpx

ROOT=Path(__file__).resolve().parents[1]
PORTS={'docflow':8311,'industrial-copilot':8312,'inventoryiq':8313}

def stop(processes):
 for process in processes:process.terminate()
 for process in processes:
  try:process.wait(timeout=5)
  except subprocess.TimeoutExpired:process.kill()

def main():
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
 evidence=ROOT/'acceptance-evidence'/stamp;evidence.mkdir(parents=True,mode=0o700)
 with tempfile.TemporaryDirectory(prefix='nxzenai-browser-suite-') as temporary:
  suite=Path(temporary)/'suite'
  shutil.copytree(ROOT,suite,ignore=shutil.ignore_patterns('*.db','*.sqlite*','.local_admin_credentials','.venv','node_modules','__pycache__','.pytest_cache','.logs','dist','acceptance-evidence','.auth_recovery_backups','*.pyc'))
  key=secrets.token_urlsafe(32);admin=secrets.token_urlsafe(24);reviewer=secrets.token_urlsafe(24)
  env={**os.environ,'NXZENAI_INTEGRATION_KEY':key,'NXZENAI_ADMIN_PASSWORD':admin,'NXZENAI_DOCFLOW_URL':'http://127.0.0.1:8311','NXZENAI_COPILOT_URL':'http://127.0.0.1:8312'}
  processes=[]
  try:
   for name,port in PORTS.items():
    processes.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],cwd=suite/name,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
   for name,port in PORTS.items():
    for _ in range(100):
     try:
      if httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=1).status_code==200:break
     except httpx.RequestError:pass
     time.sleep(.2)
    else:raise RuntimeError(f'{name} failed to start')
   config=Path(temporary)/'browser-config.json'
   config.write_text(json.dumps({'root':str(suite),'evidence':str(evidence),'ports':PORTS,'admin':admin,'reviewer':reviewer}))
   os.chmod(config,0o600)
   result=subprocess.run(['node',str(ROOT/'tests/live_browser_acceptance.mjs')],env={**os.environ,'NXZENAI_BROWSER_CONFIG':str(config)},cwd=ROOT,text=True)
   if result.returncode:raise SystemExit(result.returncode)
   print(json.dumps({'browser_acceptance':'PASS','evidence':str(evidence)},indent=2))
  finally:stop(processes)

if __name__=='__main__':main()
