"""Run real Chromium acceptance against disposable QualityVision/Knowledge services."""
import json,os,secrets,shutil,struct,subprocess,sys,tempfile,time,zlib
from datetime import datetime,timezone
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1];PORTS={'qualityvision':8414,'knowledge-assistant':8415}
def png(rgb):
 w=h=32;raw=b''.join(b'\0'+bytes(rgb)*w for _ in range(h))
 def chunk(k,d):return struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(raw))+chunk(b'IEND',b'')
def main():
 evidence=ROOT/'checkpoint-evidence'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ');evidence.mkdir(parents=True,mode=0o700)
 with tempfile.TemporaryDirectory(prefix='nx-expansion-') as temp:
  temp=Path(temp);suite=temp/'suite';shutil.copytree(ROOT,suite,ignore=shutil.ignore_patterns('*.db','*.sqlite*','.local_admin_credentials','.venv','node_modules','__pycache__','.pytest_cache','.logs','dist','acceptance-evidence','checkpoint-evidence','.git','*.pyc'))
  (temp/'reference.png').write_bytes(png((90,100,110)));(temp/'inspection.png').write_bytes(png((95,105,115)));(temp/'sop.txt').write_text('Bearing Press Maintenance SOP\n\nBefore maintenance, isolate electrical energy at panel LP-4, apply a personal lock and tag, and verify zero energy with an approved meter. Pneumatic pressure must be vented before opening the guard.\n\nRestart requires guard inspection, tool clearance, and supervisor authorization.')
  admin=secrets.token_urlsafe(24);reviewer=secrets.token_urlsafe(24);env={**os.environ,'NXZENAI_ADMIN_PASSWORD':admin};processes=[]
  try:
   for name,port in PORTS.items():processes.append(subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--host','127.0.0.1','--port',str(port)],cwd=suite/name,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
   for port in PORTS.values():
    for _ in range(100):
     try:
      if httpx.get(f'http://127.0.0.1:{port}/api/health',timeout=1).status_code==200:break
     except httpx.RequestError:pass
     time.sleep(.2)
    else:raise RuntimeError(f'port {port} failed')
   config=temp/'config.json';config.write_text(json.dumps({'evidence':str(evidence),'ports':PORTS,'admin':admin,'reviewer':reviewer,'reference':str(temp/'reference.png'),'inspection':str(temp/'inspection.png'),'sop':str(temp/'sop.txt')}));os.chmod(config,0o600)
   result=subprocess.run(['node',str(ROOT/'tests/live_expansion_acceptance.mjs')],cwd=ROOT,env={**os.environ,'NXZENAI_EXPANSION_CONFIG':str(config)})
   if result.returncode:raise SystemExit(result.returncode)
   print(json.dumps({'status':'PASS','evidence':str(evidence)},indent=2))
  finally:
   for p in processes:p.terminate()
   for p in processes:
    try:p.wait(timeout=5)
    except subprocess.TimeoutExpired:p.kill()
if __name__=='__main__':main()
