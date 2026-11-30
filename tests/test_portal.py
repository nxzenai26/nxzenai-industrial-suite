import time
from urllib.parse import parse_qs,urlparse
import httpx,pytest
from fastapi.testclient import TestClient
import portal
from platform_security import GoogleOIDC,PlatformStore,permissions_for
from shared.gateway_identity import AssertionError as IdentityAssertionError,issue,verify

@pytest.fixture
def client(tmp_path,monkeypatch):
 class Health:
  async def get(self,*args,**kwargs):return httpx.Response(200)
 monkeypatch.setenv('NXZENAI_GATEWAY_SIGNING_KEY','test-signing-key-with-at-least-thirty-two-bytes');portal.app.state.store=PlatformStore(tmp_path/'platform.db');portal.app.state.oidc=GoogleOIDC('client-id','client-secret','http://localhost:8100/auth/callback');portal.app.state.http=Health();return TestClient(portal.app)

def provision(store,role='viewer',org='plant-a',products=('docflow',)):
 now=int(time.time())
 with store.connect() as c:
  c.execute('INSERT INTO organizations VALUES(?,?,?,?)',(org,'Plant A','active',now));uid=c.execute('INSERT INTO users(external_sub,email,organization_id,role,created) VALUES(?,?,?,?,?)',('google-subject','person@example.com',org,role,now)).lastrowid
  for p in products:c.execute('INSERT INTO product_grants VALUES(?,?)',(uid,p))
 return (*store.create_session(uid),)

def test_unauthenticated_is_rejected(client):
 assert client.get('/',follow_redirects=False).headers['location']=='/login';assert client.get('/api/products').status_code==401;assert client.get('/docflow/api/documents').status_code==401

def test_dashboard_only_shows_grants(client):
 token,_=provision(portal.app.state.store,products=('docflow','energy'));r=client.get('/',cookies={portal.COOKIE:token});assert r.status_code==200 and 'DocFlow' in r.text and 'Energy Intelligence' in r.text and 'QualityVision' not in r.text and 'Knowledge Assistant' not in r.text

def test_viewer_permissions_are_read_only():
 p=permissions_for('viewer',('inventory',));assert 'inventory.stock.read' in p;assert not any(x in y for y in p for x in ('create','approve','manage'))
 assert portal._can_proxy({'role':'viewer','products':['inventory']},'inventory','api/materials','GET')
 assert not portal._can_proxy({'role':'viewer','products':['inventory']},'inventory','api/movements','POST')

def test_assertion_tamper_audience_and_expiry(monkeypatch):
 monkeypatch.setenv('NXZENAI_GATEWAY_SIGNING_KEY','test-signing-key-with-at-least-thirty-two-bytes');p={'sub':'s','email':'a@b.c','org':'o','role':'viewer','legacy_role':'viewer','permissions':['docflow.documents.read'],'sid':'sid'};token=issue(p,'docflow',now=1000);assert verify(token,'docflow',now=1001)['sub']=='s'
 with pytest.raises(IdentityAssertionError):verify(token,'inventoryiq',now=1001)
 with pytest.raises(IdentityAssertionError):verify(token[:-1]+('A' if token[-1]!='A' else 'B'),'docflow',now=1001)
 with pytest.raises(IdentityAssertionError):verify(token,'docflow',now=1061)

def test_oidc_url_has_state_nonce_pkce():
 q=parse_qs(urlparse(GoogleOIDC('client','secret','http://localhost:8100/auth/callback').authorization_url('state','nonce','verifier')).query);assert q['state']==['state'] and q['nonce']==['nonce'] and q['code_challenge_method']==['S256'] and 'code_challenge' in q

def test_oauth_state_is_single_use(client,monkeypatch):
 state=parse_qs(urlparse(client.get('/auth/google?flow=login',follow_redirects=False).headers['location']).query)['state'][0]
 async def failed(*a,**k):raise httpx.ConnectError('offline')
 monkeypatch.setattr(portal.app.state.oidc,'exchange',failed);assert client.get('/auth/callback',params={'state':state,'code':'x'},follow_redirects=False).status_code==303;assert client.get('/auth/callback',params={'state':state,'code':'x'}).status_code==400

def test_invitation_email_bound_and_one_time(tmp_path):
 store=PlatformStore(tmp_path/'p.db');now=int(time.time())
 with store.connect() as c:c.execute("INSERT INTO organizations VALUES('a','A','active',?)",(now,));admin=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES('as','admin@x.com','a','organization_admin',?)",(now,)).lastrowid
 invitation=store.invite(admin,'worker@x.com','a','operator',['energy'])
 with pytest.raises(PermissionError):store.register_invited({'sub':'wrong','email':'other@x.com'},invitation)
 assert store.register_invited({'sub':'worker','email':'worker@x.com'},invitation)['products']==['energy']
 with pytest.raises(PermissionError):store.register_invited({'sub':'again','email':'worker@x.com'},invitation)

def test_logout_csrf_and_revocation(client):
 token,csrf=provision(portal.app.state.store);cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf};assert client.post('/auth/logout',cookies=cookies).status_code==403;assert client.post('/auth/logout',cookies=cookies,headers={'X-CSRF-Token':csrf}).status_code==200;assert client.get('/api/auth/me',cookies=cookies).status_code==401

def test_admin_server_side_protected(client):
 token,_=provision(portal.app.state.store);assert client.get('/admin/',cookies={portal.COOKIE:token}).status_code==403

def test_org_admin_cannot_cross_org_invite(client):
 token,csrf=provision(portal.app.state.store,'organization_admin');r=client.post('/api/admin/invitations',cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf},headers={'X-CSRF-Token':csrf},json={'email':'x@example.com','organization_id':'other','role':'viewer','products':['docflow']});assert r.status_code==403

def test_admin_access_update_and_session_revocation(client):
 admin_token,csrf=provision(portal.app.state.store,'organization_admin');now=int(time.time())
 with portal.app.state.store.connect() as c:
  uid=c.execute("INSERT INTO users(external_sub,email,organization_id,role,created) VALUES('worker','worker@example.com','plant-a','viewer',?)",(now,)).lastrowid;c.execute("INSERT INTO product_grants VALUES(?,?)",(uid,'docflow'))
 _,worker_csrf=portal.app.state.store.create_session(uid)
 cookies={portal.COOKIE:admin_token,portal.CSRF_COOKIE:csrf};headers={'X-CSRF-Token':csrf}
 r=client.put(f'/api/admin/users/{uid}/access',cookies=cookies,headers=headers,json={'role':'operator','status':'active','products':['inventory']});assert r.status_code==200 and r.json()['products']==['inventory']
 r=client.post(f'/api/admin/users/{uid}/revoke-sessions',cookies=cookies,headers=headers);assert r.status_code==200 and r.json()['revoked_sessions']==1

def test_admin_cannot_change_own_privilege(client):
 token,csrf=provision(portal.app.state.store,'organization_admin');s=portal.app.state.store.session(token);r=client.put(f'/api/admin/users/{s["user_id"]}/access',cookies={portal.COOKIE:token,portal.CSRF_COOKIE:csrf},headers={'X-CSRF-Token':csrf},json={'role':'viewer','status':'active','products':['docflow']});assert r.status_code==403

def test_disabled_modules_not_routable(client):
 token,_=provision(portal.app.state.store)
 assert client.get('/knowledge-assistant/',cookies={portal.COOKIE:token}).status_code==404;assert client.get('/training-hub/',cookies={portal.COOKIE:token}).status_code==404

def test_super_admin_bootstrap_verified_and_one_time(tmp_path,monkeypatch):
 secret='one-time-bootstrap-secret-that-is-long';monkeypatch.setenv('NXZENAI_BOOTSTRAP_TOKEN',secret);store=PlatformStore(tmp_path/'p.db')
 with pytest.raises(PermissionError):store.bootstrap_super_admin({'sub':'x','email':'attacker@example.com','email_verified':True},secret)
 u=store.bootstrap_super_admin({'sub':'verified-sub','email':'bhargav@nxzenai.com','email_verified':True},secret);assert u['role']=='super_admin' and set(u['products'])==set(portal.PRODUCT_CONFIG)
 with pytest.raises(PermissionError):store.bootstrap_super_admin({'sub':'second','email':'bhargav@nxzenai.com','email_verified':True},secret)
