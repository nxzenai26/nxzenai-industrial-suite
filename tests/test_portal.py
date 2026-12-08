import sqlite3,time
import pytest
from fastapi.testclient import TestClient
import portal
from platform_security import PASSWORD_SCHEME,PRODUCTS,PlatformStore,password_record,permissions_for,verify_password
from shared.gateway_identity import AssertionError as IdentityAssertionError,issue,verify

PASSWORD="Strong-Local-Pass-2026"
@pytest.fixture
def client(tmp_path,monkeypatch):
 class Health:
  async def get(self,*args,**kwargs):
   import httpx
   return httpx.Response(200)
 monkeypatch.setenv("NXZENAI_GATEWAY_SIGNING_KEY","test-signing-key-with-at-least-thirty-two-bytes");monkeypatch.setenv("NXZENAI_BOOTSTRAP_TOKEN","one-time-bootstrap-secret-that-is-long")
 portal.app.state.store=PlatformStore(tmp_path/"platform.db");portal.app.state.http=Health();return TestClient(portal.app)

def create_user(store,email="person@example.com",role="viewer",org="plant-a",products=("docflow",),password=PASSWORD):
 now=int(time.time());scheme,salt,digest=password_record(password)
 with store.connect() as c:
  c.execute("INSERT OR IGNORE INTO organizations VALUES(?,?,?,?)",(org,"Plant A","active",now));uid=c.execute("INSERT INTO users(external_sub,email,organization_id,role,status,created,auth_source,password_scheme,password_salt,password_hash,password_changed,auth_epoch) VALUES(?,?,?,?,?,?,?,?,?,?,?,0)",(f"local:{email}",email,org,role,"active",now,"local",scheme,salt,digest,now)).lastrowid
  for p in products:c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,p))
 return uid
def session_for(store,**kwargs):
 uid=create_user(store,**kwargs);return (*store.create_session(uid),uid)

def test_first_bootstrap_login_and_one_time_disable(client):
 payload={"secret":"one-time-bootstrap-secret-that-is-long","password":PASSWORD};r=client.post("/api/auth/bootstrap",json=payload);assert r.status_code==200 and r.json()["role"]=="super_admin"
 with portal.app.state.store.connect() as c:
  row=c.execute("SELECT password_hash,password_salt,auth_source FROM users WHERE email='bhargav@nxzenai.com'").fetchone();assert row["password_hash"]!=PASSWORD and row["password_salt"] and row["auth_source"]=="local"
 assert client.post("/api/auth/bootstrap",json=payload).status_code==403
 fresh=TestClient(portal.app);assert fresh.post("/api/auth/login",json={"email":"bhargav@nxzenai.com","password":PASSWORD}).status_code==200

def test_login_invalid_generic_and_rate_limited(client):
 create_user(portal.app.state.store)
 for _ in range(5):
  r=client.post("/api/auth/login",json={"email":"person@example.com","password":"Wrong-Password-000"});assert r.status_code==401 and r.json()["detail"]=="Invalid email or password"
 assert client.post("/api/auth/login",json={"email":"person@example.com","password":PASSWORD}).status_code==429

def test_password_hash_uses_scrypt_and_random_salts():
 a=password_record(PASSWORD);b=password_record(PASSWORD);assert a[0]==PASSWORD_SCHEME and a[1]!=b[1] and a[2]!=b[2];assert verify_password(PASSWORD,*a) and not verify_password("Wrong-Password-000",*a)

def test_registration_requires_valid_email_bound_invitation(client):
 admin=create_user(portal.app.state.store,"admin@example.com","organization_admin");token=portal.app.state.store.invite(admin,"worker@example.com","plant-a","operator",["energy"])
 assert client.post("/api/auth/register",json={"email":"other@example.com","password":PASSWORD,"invite_token":token}).status_code==403
 r=client.post("/api/auth/register",json={"email":"worker@example.com","password":PASSWORD,"invite_token":token});assert r.status_code==200 and r.json()["role"]=="operator"
 assert client.post("/api/auth/register",json={"email":"worker@example.com","password":PASSWORD,"invite_token":token}).status_code==403

def test_expired_invitation_rejected(client):
 admin=create_user(portal.app.state.store,"admin@example.com","organization_admin");token=portal.app.state.store.invite(admin,"late@example.com","plant-a","viewer",["docflow"],lifetime=-1)
 assert client.post("/api/auth/register",json={"email":"late@example.com","password":PASSWORD,"invite_token":token}).status_code==403

def test_historical_oauth_identity_requires_explicit_invitation_activation(client):
 store=portal.app.state.store;now=int(time.time())
 with store.connect() as c:
  c.execute("INSERT INTO organizations VALUES('legacy','Legacy Org','active',?)",(now,));uid=c.execute("INSERT INTO users(external_sub,email,organization_id,role,status,created,auth_source,auth_epoch) VALUES('google-subject-unchanged','legacy@example.com','legacy','viewer','active',?,'oauth',0)",(now,)).lastrowid;c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,'docflow'));admin=c.execute("INSERT INTO users(external_sub,email,organization_id,role,status,created,auth_source,auth_epoch) VALUES('admin-sub','admin@example.com','legacy','organization_admin','active',?,'oauth',0)",(now,)).lastrowid
 assert client.post('/api/auth/login',json={'email':'legacy@example.com','password':PASSWORD}).status_code==401
 token=store.invite(admin,'legacy@example.com','legacy','viewer',['docflow']);assert client.post('/api/auth/register',json={'email':'legacy@example.com','password':PASSWORD,'invite_token':token}).status_code==200
 with store.connect() as c:
  row=c.execute("SELECT external_sub,auth_source FROM users WHERE id=?",(uid,)).fetchone();assert row['external_sub']=='google-subject-unchanged' and row['auth_source']=='local_linked'

def test_oauth_endpoints_retired_and_legacy_session_invalid(tmp_path):
 store=PlatformStore(tmp_path/"legacy.db");uid=create_user(store);token,csrf=store.create_session(uid)
 with store.connect() as c:c.execute("UPDATE sessions SET auth_epoch=-1 WHERE token_hash IS NOT NULL")
 portal.app.state.store=store;client=TestClient(portal.app);assert client.get("/auth/google").status_code==410 and client.get("/auth/callback").status_code==410;assert client.get("/api/auth/me",cookies={portal.COOKIE:token}).status_code==401

def test_session_expiry_logout_and_csrf(client):
 token,csrf,uid=session_for(portal.app.state.store);cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};assert client.post("/auth/logout",cookies=cookies).status_code==403;assert client.post("/auth/logout",cookies=cookies,headers={"X-CSRF-Token":csrf}).status_code==200;assert client.get("/api/auth/me",cookies=cookies).status_code==401
 expired,_=portal.app.state.store.create_session(uid,lifetime=-1);assert client.get("/api/auth/me",cookies={portal.COOKIE:expired}).status_code==401

def test_dashboard_only_shows_grants_and_disabled_modules(client):
 token,_,_=session_for(portal.app.state.store,products=("docflow","energy"));r=client.get("/",cookies={portal.COOKIE:token});assert r.status_code==200 and "DocFlow" in r.text and "Energy Intelligence" in r.text and "QualityVision" not in r.text
 assert client.get("/knowledge-assistant/",cookies={portal.COOKIE:token}).status_code==404 and client.get("/training-hub/",cookies={portal.COOKIE:token}).status_code==404

def test_viewer_cannot_write_and_unauthenticated_rejected(client):
 assert not portal._can_proxy({"role":"viewer","products":["inventory"]},"inventory","api/movements","POST")
 assert client.get("/api/products").status_code==401 and client.get("/docflow/api/documents").status_code==401

def test_inventory_requisition_decision_uses_explicit_approval_permission():
 path="api/requisitions/42/decision"
 for role in ("reviewer","manager","super_admin","organization_admin"):
  assert portal._can_proxy({"role":role,"products":["inventory"]},"inventory",path,"POST"),role
 for role in ("operator","viewer"):
  assert not portal._can_proxy({"role":role,"products":["inventory"]},"inventory",path,"POST"),role
 assert not portal._can_proxy({"role":"reviewer","products":["docflow"]},"inventory",path,"POST")

def test_pilot_governance_routes_use_existing_review_permissions():
 for path in ("api/materials/master/import","api/purchase-orders/confirmed/import"):
  assert portal._can_proxy({"role":"reviewer","products":["inventory"]},"inventory",path,"POST")
  assert not portal._can_proxy({"role":"operator","products":["inventory"]},"inventory",path,"POST")
 assert portal._can_proxy({"role":"reviewer","products":["quality"]},"quality","api/capture-profiles","POST")
 assert not portal._can_proxy({"role":"operator","products":["quality"]},"quality","api/capture-profiles","POST")

def test_isolated_demo_identity_preparation_uses_secure_existing_flows(tmp_path):
 from prepare_client_demo import DEMO_USERS,prepare
 target=tmp_path/"isolated"/"platform.db";passwords={name:f"Secure-{name.title()}-Password-2026!" for name in ("super_admin","operator","reviewer","viewer")}
 result=prepare(target,passwords)
 assert result["organization"]=="synthetic-demo" and len(result["users"])==4
 store=PlatformStore(target)
 for role,email in DEMO_USERS.items():
  user=store.authenticate(email,passwords[role],"demo-test");assert user["role"]==role and set(user["products"])==set(PRODUCTS)
 with store.connect() as connection:
  assert connection.execute("SELECT COUNT(*) FROM invitations WHERE used=1").fetchone()[0]==3
  assert connection.execute("SELECT COUNT(*) FROM audit WHERE event IN ('registration.completed','super_admin.bootstrapped')").fetchone()[0]==4
 with pytest.raises(FileExistsError):prepare(target,passwords)

def test_signed_assertion_tamper_org_audience_and_expiry(monkeypatch):
 monkeypatch.setenv("NXZENAI_GATEWAY_SIGNING_KEY","test-signing-key-with-at-least-thirty-two-bytes");p={"sub":"s","email":"a@b.c","org":"o","role":"viewer","legacy_role":"viewer","permissions":["docflow.documents.read"],"sid":"sid"};token=issue(p,"docflow",now=1000);assert verify(token,"docflow",now=1001)["sub"]=="s"
 for audience,stamp,value in (("inventoryiq",1001,token),("docflow",1061,token),("docflow",1001,token[:-1]+("A" if token[-1]!="A" else "B"))):
  with pytest.raises(IdentityAssertionError):verify(value,audience,now=stamp)

def test_admin_scope_access_update_and_session_revoke(client):
 token,csrf,admin=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin");worker=create_user(portal.app.state.store,"worker@example.com");worker_token,_=portal.app.state.store.create_session(worker);cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};headers={"X-CSRF-Token":csrf}
 r=client.put(f"/api/admin/users/{worker}/access",cookies=cookies,headers=headers,json={"role":"operator","status":"active","products":["inventory"]});assert r.status_code==200
 assert client.post(f"/api/admin/users/{worker}/revoke-sessions",cookies=cookies,headers=headers).json()["revoked_sessions"]==1;assert client.get("/api/auth/me",cookies={portal.COOKIE:worker_token}).status_code==401
 assert client.put(f"/api/admin/users/{admin}/access",cookies=cookies,headers=headers,json={"role":"viewer","status":"active","products":["docflow"]}).status_code==403

def test_cross_organization_admin_rejected(client):
 token,csrf,_=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin");cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};r=client.post("/api/admin/invitations",cookies=cookies,headers={"X-CSRF-Token":csrf},json={"email":"x@example.com","organization_id":"other","role":"viewer","products":["docflow"]});assert r.status_code==403

def test_suspended_account_cannot_login(client):
 uid=create_user(portal.app.state.store)
 with portal.app.state.store.connect() as c:c.execute("UPDATE users SET status='suspended' WHERE id=?",(uid,))
 assert client.post("/api/auth/login",json={"email":"person@example.com","password":PASSWORD}).status_code==401

def test_team_routes_are_discoverable_and_non_admin_sees_only_my_access(client):
 assert client.get("/team/",follow_redirects=False).headers["location"].startswith("/login")
 viewer_token,_,_=session_for(portal.app.state.store,email="viewer@example.com",products=("docflow","energy"))
 r=client.get("/team/",cookies={portal.COOKIE:viewer_token});assert r.status_code==200 and "Your platform permissions" in r.text and "viewer@example.com" in r.text
 assert "admin@example.com" not in r.text
 denied=client.get("/admin/team",cookies={portal.COOKIE:viewer_token});assert denied.status_code==403 and "Team administration is restricted" in denied.text
 admin_token,_,_=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin")
 assert client.get("/team/",cookies={portal.COOKIE:admin_token},follow_redirects=False).headers["location"]=="/admin/team"
 browser_error=client.get("/not-a-module/",headers={"Accept":"text/html"});assert browser_error.status_code==404 and "Page unavailable" in browser_error.text and "Unknown module" in browser_error.text

def test_invitation_listing_expiry_revoke_and_audit(client):
 token,csrf,_=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin");cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};headers={"X-CSRF-Token":csrf}
 created=client.post("/api/admin/invitations",cookies=cookies,headers=headers,json={"email":"invited@example.com","organization_id":"plant-a","role":"reviewer","products":["quality"],"expiry_hours":8});assert created.status_code==200
 registration_token=created.json()["registration_url"].split("invite=",1)[1];overview=client.get("/api/admin/overview",cookies=cookies).json();invitation=overview["invitations"][0]
 assert invitation["email"]=="invited@example.com" and "token_hash" not in invitation and invitation["revoked"]==0
 assert client.post(f"/api/admin/invitations/{invitation['id']}/revoke",cookies=cookies,headers=headers).status_code==200
 assert client.post("/api/auth/register",json={"email":"invited@example.com","password":PASSWORD,"invite_token":registration_token}).status_code==403
 events=[x["event"] for x in client.get("/api/admin/overview",cookies=cookies).json()["audit"]];assert "invitation.revoked" in events
 restarted=PlatformStore(portal.app.state.store.path)
 with restarted.connect() as c:assert c.execute("SELECT revoked FROM invitations WHERE id=?",(invitation["id"],)).fetchone()[0]==1

def test_org_admin_cannot_grant_peer_role_or_revoke_other_org_invite(client):
 token,csrf,admin=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin");cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};headers={"X-CSRF-Token":csrf}
 assert client.post("/api/admin/invitations",cookies=cookies,headers=headers,json={"email":"peer@example.com","organization_id":"plant-a","role":"organization_admin","products":["docflow"]}).status_code==403
 peer=create_user(portal.app.state.store,"peer-admin@example.com","organization_admin","plant-a")
 assert client.put(f"/api/admin/users/{peer}/access",cookies=cookies,headers=headers,json={"role":"viewer","status":"active","products":["docflow"]}).status_code==403
 assert client.post(f"/api/admin/users/{peer}/revoke-sessions",cookies=cookies,headers=headers).status_code==403
 other_admin=create_user(portal.app.state.store,"other-admin@example.com","organization_admin","plant-b")
 invitation_token=portal.app.state.store.invite(other_admin,"other-user@example.com","plant-b","viewer",["docflow"])
 with portal.app.state.store.connect() as c:invitation_id=c.execute("SELECT id FROM invitations WHERE token_hash=?",(__import__('hashlib').sha256(invitation_token.encode()).hexdigest(),)).fetchone()[0]
 assert client.post(f"/api/admin/invitations/{invitation_id}/revoke",cookies=cookies,headers=headers).status_code==403

def test_product_revocation_is_immediate_for_existing_session(client):
 admin_token,csrf,_=session_for(portal.app.state.store,email="admin@example.com",role="organization_admin");worker=create_user(portal.app.state.store,"worker@example.com","operator",products=("docflow","energy"));worker_token,_=portal.app.state.store.create_session(worker)
 r=client.put(f"/api/admin/users/{worker}/access",cookies={portal.COOKIE:admin_token,portal.CSRF_COOKIE:csrf},headers={"X-CSRF-Token":csrf},json={"role":"operator","status":"active","products":["energy"]});assert r.status_code==200
 me=client.get("/api/auth/me",cookies={portal.COOKIE:worker_token});assert me.status_code==200 and me.json()["products"]==["energy"]
 assert not portal._can_proxy(portal.app.state.store.session(worker_token),"docflow","api/documents","GET")

def test_branded_shell_assets_and_product_rewrite(client):
 token,_,_=session_for(portal.app.state.store,email="designer@example.com",role="viewer",products=("docflow","energy"))
 dashboard=client.get("/",cookies={portal.COOKIE:token});assert dashboard.status_code==200 and '/assets/nxzenai-logo.webp' in dashboard.text and 'nx-shell-sidebar' in dashboard.text
 assert client.get('/assets/industrial-ui.css').status_code==200 and client.get('/assets/industrial-ui.js').status_code==200 and client.get('/assets/nxzenai-logo.webp').status_code==200
 session=portal.app.state.store.session(token);rewritten=portal._rewrite(b'<html><head></head><body><header>legacy</header><main><a href="/api/items">Items</a></main></body></html>','text/html','/docflow',session).decode()
 assert 'class="nx-gateway"' in rewritten and 'nx-suite-shell' in rewritten and 'aria-current="page"' in rewritten and 'href="/docflow/api/items"' in rewritten
