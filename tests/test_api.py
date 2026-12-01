import pytest

@pytest.fixture()
def client(tmp_path,monkeypatch):
 monkeypatch.setenv("DATABASE_PATH",str(tmp_path/"test.db"));monkeypatch.setenv("ADMIN_API_TOKEN","test-token");monkeypatch.setenv("WEBHOOK_SECRET","hook-secret");monkeypatch.setenv("ADMIN_USERNAME","owner");monkeypatch.setenv("ADMIN_PASSWORD","strong-test-password")
 from src import app as module
 module.init_db();module.app.config.update(TESTING=True,SECRET_KEY="test-secret")
 return module.app.test_client()

def test_health(client):assert client.get("/health").json["status"]=="ok"
def test_api_requires_token(client):
 assert client.get("/api/leads").status_code==401
 assert client.get("/api/leads",headers={"Authorization":"Bearer test-token"}).status_code==200
def test_webhook_rejects_bad_secret(client):assert client.post("/api/webhooks/own-form",json={}).status_code==401
def test_empty_external_id_allows_multiple_leads(client):
 h={"Authorization":"Bearer test-token"}
 for _ in range(2):assert client.post("/api/leads",headers=h,json={"source_name":"manual","full_name":"Buyer"}).status_code==201
def test_invalid_budget_rejected(client):
 r=client.post("/api/leads",headers={"Authorization":"Bearer test-token"},json={"source_name":"manual","budget_min":500,"budget_max":100})
 assert r.status_code==400
def test_login_and_project_create(client):
 assert client.get("/login").status_code==200
 with client.session_transaction() as s: login_csrf=s["csrf_token"]
 assert client.post("/login",data={"csrf_token":login_csrf,"username":"owner","password":"strong-test-password"}).status_code==302
 assert client.get("/projects").status_code==200
 with client.session_transaction() as s:token=s["csrf_token"]
 assert client.post("/projects",data={"csrf_token":token,"name":"Rampura Heights","property_type":"Flat","area":"Rampura"}).status_code==302
 assert b"Rampura Heights" in client.get("/projects").data
def test_project_match_and_hot_notification(client):
 h={"Authorization":"Bearer test-token"}
 client.post("/api/projects",headers=h,json={"name":"Banasree Flat","property_type":"Flat","area":"Banasree","budget_min":5000000,"budget_max":10000000})
 r=client.post("/api/leads",headers=h,json={"source_name":"manual","full_name":"Buyer","message":"আমি ফ্ল্যাট কিনতে চাই","property_type":"Flat","preferred_area":"Banasree","budget_min":6000000,"purchase_timeline":"১ মাস","consent_to_contact":True})
 assert r.status_code==201
 lead=client.get("/api/leads",headers=h).json[0]
 assert lead["priority"]=="hot" and lead["project_matches"][0]["name"]=="Banasree Flat"
 assert client.get("/api/notifications",headers=h).json[0]["title"]=="নতুন Hot Buyer Lead"

def test_public_form_requires_consent_and_csrf(client):
 page=client.get("/lead-form")
 assert page.status_code==200
 with client.session_transaction() as s:token=s["csrf_token"]
 bad=client.post("/lead-form",data={"csrf_token":token,"full_name":"Test"})
 assert bad.status_code==302
 good=client.post("/lead-form",data={"csrf_token":token,"full_name":"Test Buyer","consent_to_contact":"1","preferred_area":"Dhaka"})
 assert good.status_code==302
 assert client.post("/lead-form",data={"csrf_token":token,"website":"spam","consent_to_contact":"1"}).status_code==400

def test_all_html_pages_render(client):
 client.get("/login")
 with client.session_transaction() as s: token=s["csrf_token"]
 client.post("/login",data={"csrf_token":token,"username":"owner","password":"strong-test-password"})
 assert client.get("/").status_code==200
 assert client.get("/projects").status_code==200
 assert client.get("/leads").status_code==200
 assert client.get("/notifications").status_code==200
 assert client.get("/static/app.css").status_code==200

def test_google_webhook_validates_key_and_saves_lead(client,monkeypatch):
 monkeypatch.setenv("GOOGLE_LEAD_WEBHOOK_SECRET","google-secret")
 payload={"google_key":"google-secret","lead_id":"g-123","user_column_data":[{"column_id":"FULL_NAME","string_value":"Google Buyer"},{"column_id":"PHONE_NUMBER","string_value":"+8801700000000"},{"column_id":"PROPERTY_TYPE","string_value":"Flat"},{"column_id":"PREFERRED_LOCATION","string_value":"Banasree"},{"column_id":"CONTACT_CONSENT","string_value":"Yes"}]}
 assert client.post("/api/webhooks/google",json={**payload,"google_key":"wrong"}).status_code==401
 response=client.post("/api/webhooks/google",json=payload)
 assert response.status_code==200 and response.json=={}
 leads=client.get("/api/leads",headers={"Authorization":"Bearer test-token"}).json
 assert len(leads)==1 and leads[0]["full_name"]=="Google Buyer" and leads[0]["consent_to_contact"]==1

def test_google_webhook_deduplicates_lead_id(client,monkeypatch):
 monkeypatch.setenv("GOOGLE_LEAD_WEBHOOK_SECRET","google-secret")
 payload={"google_key":"google-secret","lead_id":"g-dup","user_column_data":[{"column_id":"FULL_NAME","string_value":"Buyer"}]}
 assert client.post("/api/webhooks/google",json=payload).status_code==200
 assert client.post("/api/webhooks/google",json=payload).status_code==200
 assert len(client.get("/api/leads",headers={"Authorization":"Bearer test-token"}).json)==1

def test_google_test_payload_is_acknowledged_without_storage(client,monkeypatch):
 monkeypatch.setenv("GOOGLE_LEAD_WEBHOOK_SECRET","google-secret")
 response=client.post("/api/webhooks/google",json={"google_key":"google-secret","is_test":True,"lead_id":"test-1"})
 assert response.status_code==200 and response.json=={}
 assert client.get("/api/leads",headers={"Authorization":"Bearer test-token"}).json==[]

def test_meta_webhook_verification_challenge(client,monkeypatch):
 monkeypatch.setenv("META_VERIFY_TOKEN","verify-me")
 response=client.get("/api/webhooks/meta?hub.mode=subscribe&hub.verify_token=verify-me&hub.challenge=12345")
 assert response.status_code==200 and response.text=="12345"
 assert client.get("/api/webhooks/meta?hub.mode=subscribe&hub.verify_token=wrong&hub.challenge=12345").status_code==403

def test_admin_can_add_manual_lead(client):
 client.get("/login")
 with client.session_transaction() as s: token=s["csrf_token"]
 client.post("/login",data={"csrf_token":token,"username":"owner","password":"strong-test-password"})
 with client.session_transaction() as s: token=s["csrf_token"]
 response=client.post("/leads/new",data={"csrf_token":token,"full_name":"Manual Buyer","phone":"+8801700000000","property_type":"Flat","preferred_area":"Rampura","consent_to_contact":"1"})
 assert response.status_code==302 and response.location.endswith("/leads")
 assert b"Manual Buyer" in client.get("/leads").data

def test_connections_page_shows_provider_setup_without_secrets(client,monkeypatch):
 monkeypatch.setenv("META_VERIFY_TOKEN","verify-secret")
 monkeypatch.setenv("META_APP_SECRET","app-secret")
 monkeypatch.setenv("META_PAGE_ACCESS_TOKEN","page-token")
 monkeypatch.setenv("GOOGLE_LEAD_WEBHOOK_SECRET","google-secret")
 client.get("/login")
 with client.session_transaction() as s: token=s["csrf_token"]
 client.post("/login",data={"csrf_token":token,"username":"owner","password":"strong-test-password"})
 response=client.get("/connections")
 assert response.status_code==200
 assert b"Facebook / Meta" in response.data
 assert b"Google Ads" in response.data
 assert b"/api/webhooks/meta" in response.data
 assert b"/api/webhooks/google" in response.data
 assert b"page-token" not in response.data and b"app-secret" not in response.data
