"""Inspect and clean-start the unified six-product archive with disposable state."""
import argparse,json,os,secrets,subprocess,sys,tarfile,tempfile,time
from pathlib import Path
import httpx

ALL_PRODUCTS=["docflow","industrial-copilot","inventoryiq","qualityvision","knowledge-assistant","predictive-maintenance","energy-intelligence","training-hub"]
ACTIVE=[("docflow",8611,"docflow","NXZENAI_DOCFLOW_INTERNAL_URL"),("industrial-copilot",8612,"industrial-copilot","NXZENAI_COPILOT_INTERNAL_URL"),("inventoryiq",8613,"inventoryiq","NXZENAI_INVENTORY_INTERNAL_URL"),("qualityvision",8614,"qualityvision","NXZENAI_QUALITY_INTERNAL_URL"),("predictive-maintenance",8616,"predictive-maintenance","NXZENAI_MAINTENANCE_INTERNAL_URL"),("energy-intelligence",8617,"energy-intelligence","NXZENAI_ENERGY_INTERNAL_URL")]
FORBIDDEN_NAMES={".local_admin_credentials",".env","node_modules",".venv",".git",".logs",".auth_recovery_backups","__pycache__",".pytest_cache","dist","acceptance-evidence","checkpoint-evidence","checkpoint2-evidence","final-evidence"}
FORBIDDEN_SUFFIXES={".db",".sqlite",".sqlite3",".pem",".key",".token",".log",".pyc"}
REQUIRED={"start_all.sh","test_all.sh","verify_live.py","README.md","package.json","platform_security.py","prepare_client_demo.py","shared/gateway_identity.py","shared/industrial_ui.css","shared/industrial_ui.js","brand-asset/nxzenai-logo.webp","tests/run_unified_live.sh","tests/live_unified_gateway.mjs","tests/live_client_demo_stateful.mjs","synthetic-demo/predictive-maintenance-readings.csv","synthetic-demo/predictive-maintenance-expected.json","release-docs/LOCAL_AUTH_IMPLEMENTATION_REPORT.md","release-docs/LOCAL_AUTH_SETUP.md","release-docs/LOCAL_AUTH_RBAC_TEST_REPORT.md","release-docs/LOCAL_AUTH_RELEASE_NOTES.md","release-docs/TEAM_ACCESS_RBAC_TEST_REPORT.md","release-docs/INDUSTRIAL_UI_DESIGN_SYSTEM.md","release-docs/SIX_PRODUCT_VISUAL_ACCEPTANCE_REPORT.md","release-docs/TEAM_UI_RELEASE_REPORT.md","release-docs/FINAL_UI_REDESIGN_REPORT.md","release-docs/FINAL_UI_DESIGN_SYSTEM.md","release-docs/FINAL_UI_VISUAL_ACCEPTANCE.md","release-docs/FINAL_UI_RELEASE_NOTES.md","release-docs/CLIENT_DEMO_GAP_CLOSURE_REPORT.md","release-docs/CLIENT_DEMO_FINAL_FEATURE_MATRIX.csv","release-docs/CLIENT_DEMO_RUNBOOK.md","release-docs/CLIENT_DEMO_RELEASE_NOTES.md",*ALL_PRODUCTS}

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
  key=secrets.token_urlsafe(48);bootstrap=secrets.token_urlsafe(32);password="Package-Local-Pass-2026";platform_db=state/"platform.db";base={**os.environ,"PYTHONPATH":str(root),"NXZENAI_GATEWAY_MODE":"1","NXZENAI_GATEWAY_SIGNING_KEY":key,"NXZENAI_SERVICE_ORG":"nxzenai","NXZENAI_PLATFORM_DB":str(platform_db),"NXZENAI_BOOTSTRAP_TOKEN":bootstrap}
  try:
   for folder,port,audience,url_env in ACTIVE:
    app_state=state/folder;app_state.mkdir();env={**base,"APP_DB":str(app_state/"application.db"),"APP_CREDENTIAL_FILE":str(app_state/"credentials"),"NXZENAI_SERVICE_AUDIENCE":audience}
    procs.append(subprocess.Popen([sys.executable,"-m","uvicorn","app:app","--host","127.0.0.1","--port",str(port)],cwd=root/folder,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL));base[url_env]=f"http://127.0.0.1:{port}"
   provision='''import os\nfrom platform_security import PlatformStore\nPlatformStore().bootstrap_super_admin(os.environ["NXZENAI_BOOTSTRAP_TOKEN"],os.environ["PACKAGE_PASSWORD"])''';subprocess.check_call([sys.executable,"-c",provision],cwd=root,env={**base,"PACKAGE_PASSWORD":password},stdout=subprocess.DEVNULL)
   procs.append(subprocess.Popen([sys.executable,"-m","uvicorn","portal:app","--host","127.0.0.1","--port","8610"],cwd=root,env=base,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL))
   for _,port,_,_ in ACTIVE:wait(f"http://127.0.0.1:{port}/api/health")
   wait("http://127.0.0.1:8610/health");client=httpx.Client(base_url="http://127.0.0.1:8610",timeout=10);login=client.post("/api/auth/login",json={"email":"bhargav@nxzenai.com","password":password});assert login.status_code==200,login.text
   assert client.get("/").status_code==200
   assert client.get("/admin/team").status_code==200
   for slug in ("docflow","copilot","inventory","quality","maintenance","energy"):
    response=client.get(f"/{slug}/");assert response.status_code==200,(slug,response.status_code)
   for port in (8611,8612,8613,8614,8616,8617):assert httpx.get(f"http://127.0.0.1:{port}/api/auth/me").status_code==401
   print(json.dumps({"status":"PASS","archive":str(args.archive),"authentication":"local password","forbidden_artifacts":0,"source_folders":8,"active_services":6,"single_origin_routes":6,"direct_bypass_rejected":6,"knowledge_assistant_started":False,"training_hub_started":False},indent=2))
  finally:stop(procs)
if __name__=="__main__":main()
