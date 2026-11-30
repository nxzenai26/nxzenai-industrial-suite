"""Inspect and clean-start the unified six-product archive with disposable state."""
import argparse,json,os,secrets,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
import httpx

ALL_PRODUCTS=["docflow","industrial-copilot","inventoryiq","qualityvision","knowledge-assistant","predictive-maintenance","energy-intelligence","training-hub"]
ACTIVE=[("docflow",8611,"docflow","NXZENAI_DOCFLOW_INTERNAL_URL"),("industrial-copilot",8612,"industrial-copilot","NXZENAI_COPILOT_INTERNAL_URL"),("inventoryiq",8613,"inventoryiq","NXZENAI_INVENTORY_INTERNAL_URL"),("qualityvision",8614,"qualityvision","NXZENAI_QUALITY_INTERNAL_URL"),("predictive-maintenance",8616,"predictive-maintenance","NXZENAI_MAINTENANCE_INTERNAL_URL"),("energy-intelligence",8617,"energy-intelligence","NXZENAI_ENERGY_INTERNAL_URL")]
FORBIDDEN_NAMES={".local_admin_credentials",".env","node_modules",".venv",".git",".logs",".auth_recovery_backups","__pycache__",".pytest_cache","dist","acceptance-evidence","checkpoint-evidence","checkpoint2-evidence","final-evidence"}
FORBIDDEN_SUFFIXES={".db",".sqlite",".sqlite3",".pem",".key",".token",".log",".pyc"}
REQUIRED={"start_all.sh","test_all.sh","verify_live.py","README.md","package.json","platform_security.py","shared/gateway_identity.py","tests/run_unified_live.sh","tests/live_unified_gateway.mjs","release-docs/UNIFIED_PLATFORM_P1_REPORT.md","release-docs/GOOGLE_OAUTH_SETUP.md","release-docs/RBAC_PERMISSION_MATRIX.md","release-docs/SIX_PRODUCT_GATEWAY_TEST_REPORT.md","release-docs/CLIENT_DEMO_DEPLOYMENT_GUIDE.md","release-docs/UNIFIED_PLATFORM_RELEASE_NOTES.md",*ALL_PRODUCTS}

def safe_extract(bundle,extract):
 root=extract.resolve()
 for member in bundle.getmembers():
  target=(extract/member.name).resolve()
  if os.path.commonpath((root,target))!=str(root):raise AssertionError(f"Unsafe archive path: {member.name}")
  if member.issym() or member.islnk():raise AssertionError(f"Archive links are not allowed: {member.name}")
  if not(member.isdir() or member.isfile()):raise AssertionError(f"Special archive entry: {member.name}")
 bundle.extractall(extract)
def stop(procs):
 for p in procs:p.terminate()
 for p in procs:
  try:p.wait(timeout=5)
  except subprocess.TimeoutExpired:p.kill()
def wait(url):
 for _ in range(120):
  try:
   if httpx.get(url,timeout=.5).status_code==200:return
  except httpx.RequestError:pass
  time.sleep(.2)
 raise RuntimeError(f"Service did not start: {url}")

def main():
 parser=argparse.ArgumentParser();parser.add_argument("archive",type=Path);args=parser.parse_args();procs=[]
 with tempfile.TemporaryDirectory(prefix="nxzenai-unified-package-") as raw:
  temp=Path(raw);extract=temp/"extract";state=temp/"state";extract.mkdir();state.mkdir(mode=0o700)
  with tarfile.open(args.archive,"r:gz") as bundle:safe_extract(bundle,extract)
  roots=[x for x in extract.iterdir() if x.is_dir()];root=roots[0] if len(roots)==1 else extract
  violations=[str(x.relative_to(root)) for x in root.rglob("*") if x.name in FORBIDDEN_NAMES or x.suffix.lower() in FORBIDDEN_SUFFIXES]
  if violations:raise AssertionError(f"Forbidden artifacts: {violations}")
  missing=sorted(x for x in REQUIRED if not(root/x).exists())
  if missing:raise AssertionError(f"Missing packaged contents: {missing}")
  for launcher in ("start_all.sh","test_all.sh","tests/run_unified_live.sh"):
   if not os.access(root/launcher,os.X_OK):raise AssertionError(f"Not executable: {launcher}")
  key=secrets.token_urlsafe(48);platform_db=state/"platform.db";base={**os.environ,"PYTHONPATH":str(root),"NXZENAI_GATEWAY_MODE":"1","NXZENAI_GATEWAY_SIGNING_KEY":key,"NXZENAI_SERVICE_ORG":"nxzenai","NXZENAI_PLATFORM_DB":str(platform_db)}
  try:
   for folder,port,audience,url_env in ACTIVE:
    app_state=state/folder;app_state.mkdir();env={**base,"APP_DB":str(app_state/"application.db"),"APP_CREDENTIAL_FILE":str(app_state/"credentials"),"NXZENAI_SERVICE_AUDIENCE":audience}
    procs.append(subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port",str(port)],cwd=root/folder,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL));base[url_env]=f"http://127.0.0.1:{port}"
   provision='''import time\nfrom platform_security import PlatformStore,PRODUCTS\ns=PlatformStore();now=int(time.time())\nwith s.connect() as c:\n c.execute("INSERT INTO organizations VALUES(?,?,?,?)",("nxzenai","Package QA","active",now));uid=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES(?,?,?,?,?)",("package-sub","qa@example.invalid","nxzenai","super_admin",now)).lastrowid\n for p in PRODUCTS:c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,p))\nprint(*s.create_session(uid))'''
   session,csrf=subprocess.check_output([sys.executable,"-c",provision],cwd=root,env=base,text=True).split()
   procs.append(subprocess.Popen([sys.executable,"-m","uvicorn","portal:app","--host","127.0.0.1","--port","8610"],cwd=root,env=base,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
   for _,port,_,_ in ACTIVE:wait(f"http://127.0.0.1:{port}/api/health")
   wait("http://127.0.0.1:8610/health");cookies={"nxzenai_platform_session":session,"nxzenai_csrf":csrf}
   assert httpx.get("http://127.0.0.1:8610/",cookies=cookies).status_code==200
   for slug in ("docflow","copilot","inventory","quality","maintenance","energy"):
    response=httpx.get(f"http://127.0.0.1:8610/{slug}/",cookies=cookies,timeout=10);assert response.status_code==200,(slug,response.status_code)
   for port in (8611,8612,8613,8614,8616,8617):assert httpx.get(f"http://127.0.0.1:{port}/api/auth/me").status_code==401
   print(json.dumps({"status":"PASS","archive":str(args.archive),"forbidden_artifacts":0,"source_folders":8,"active_services":6,"single_origin_routes":6,"direct_bypass_rejected":6,"knowledge_assistant_started":False,"training_hub_started":False},indent=2))
  finally:stop(procs)
if __name__=="__main__":main()
