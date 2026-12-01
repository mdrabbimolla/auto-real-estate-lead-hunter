import hmac,json,os,secrets,hashlib,urllib.parse,urllib.request,urllib.error
from functools import wraps
from flask import Flask,jsonify,request,render_template,redirect,url_for,session,flash
from dotenv import load_dotenv
from .db import connect,init_db
from .scoring import score_lead
load_dotenv()
app=Flask(__name__,template_folder="../templates",static_folder="../static")
app.config.update(SECRET_KEY=os.getenv("APP_SECRET_KEY") or secrets.token_hex(32),MAX_CONTENT_LENGTH=1024*1024,SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Lax",SESSION_COOKIE_SECURE=os.getenv("COOKIE_SECURE","0")=="1")
init_db()
def clean(v,n=500): return str(v or "").strip()[:n]
def require_admin(fn):
 @wraps(fn)
 def w(*a,**k):
  token=os.getenv("ADMIN_API_TOKEN",""); got=request.headers.get("Authorization","")
  if not token or not hmac.compare_digest(got,"Bearer "+token): return jsonify(error="unauthorized"),401
  return fn(*a,**k)
 return w
def require_login(fn):
 @wraps(fn)
 def w(*a,**k):
  if not session.get("authenticated"): return redirect(url_for("login"))
  return fn(*a,**k)
 return w
def csrf_ok(): return bool(session.get("csrf_token")) and hmac.compare_digest(session["csrf_token"],request.form.get("csrf_token",""))
@app.context_processor
def inject_csrf():
 if not session.get("csrf_token"): session["csrf_token"]=secrets.token_urlsafe(32)
 return {"csrf_token":session.get("csrf_token","")}
@app.get("/health")
def health(): return jsonify(status="ok",service="auto-real-estate-lead-hunter")
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  if not csrf_ok(): return "Invalid CSRF token",400
  u,p=os.getenv("ADMIN_USERNAME",""),os.getenv("ADMIN_PASSWORD","")
  if u and p and hmac.compare_digest(clean(request.form.get("username"),100),u) and hmac.compare_digest(request.form.get("password",""),p):
   session.clear();session["authenticated"]=True;session["csrf_token"]=secrets.token_urlsafe(32);return redirect("/")
  flash("লগইন তথ্য সঠিক নয় অথবা অ্যাডমিন লগইন কনফিগার করা হয়নি।","error")
 return render_template("login.html")
@app.post("/logout")
@require_login
def logout():
 if not csrf_ok(): return "Invalid CSRF token",400
 session.clear();return redirect("/login")
@app.get("/")
@require_login
def dashboard():
 with connect() as db:
  stats={r["priority"]:r["n"] for r in db.execute("SELECT priority,COUNT(*) n FROM leads GROUP BY priority")}
  projects=db.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
  leads=db.execute("SELECT * FROM leads ORDER BY score DESC,created_at DESC LIMIT 20").fetchall()
  unread=db.execute("SELECT COUNT(*) FROM notifications WHERE is_read=0").fetchone()[0]
 return render_template("dashboard.html",stats=stats,projects=projects,leads=leads,unread=unread)
@app.get("/projects")
@require_login
def projects_page():
 with connect() as db: rows=db.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
 return render_template("projects.html",projects=rows)
@app.post("/projects")
@require_login
def add_project():
 if not csrf_ok(): return "Invalid CSRF token",400
 f=request.form;name,typ,area=clean(f.get("name"),120),clean(f.get("property_type"),80),clean(f.get("area"),120)
 try:
  lo=float(f["budget_min"]) if f.get("budget_min") else None;hi=float(f["budget_max"]) if f.get("budget_max") else None;size=int(f["size_sqft"]) if f.get("size_sqft") else None
  if not all((name,typ,area)) or (lo is not None and lo<0) or (hi is not None and hi<0) or (lo is not None and hi is not None and lo>hi) or (size is not None and size<0): raise ValueError()
 except ValueError:
  flash("প্রজেক্টের তথ্য বা বাজেট সঠিক নয়।","error");return redirect("/projects")
 with connect() as db: db.execute("INSERT INTO projects(name,property_type,area,budget_min,budget_max,size_sqft,description) VALUES(?,?,?,?,?,?,?)",(name,typ,area,lo,hi,size,clean(f.get("description"),2000)))
 flash("প্রজেক্ট যোগ হয়েছে।","success");return redirect("/projects")
def match_projects(db,lid,f):
 for p in db.execute("SELECT * FROM projects WHERE status='active'").fetchall():
  pts=0;area=f["preferred_area"].casefold();typ=f["property_type"].casefold()
  if area and (area in p["area"].casefold() or p["area"].casefold() in area): pts+=50
  if typ and (typ in p["property_type"].casefold() or p["property_type"].casefold() in typ): pts+=30
  lo,hi=f["budget_min"],f["budget_max"]
  if lo is not None or hi is not None:
   if (p["budget_min"] is None or hi is None or p["budget_min"]<=hi) and (p["budget_max"] is None or lo is None or p["budget_max"]>=lo): pts+=20
  if pts: db.execute("INSERT OR REPLACE INTO lead_projects(lead_id,project_id,match_score) VALUES(?,?,?)",(lid,p["id"],pts))
def save_lead(data,source):
 try:
  lo=float(data["budget_min"]) if data.get("budget_min") not in (None,"") else None;hi=float(data["budget_max"]) if data.get("budget_max") not in (None,"") else None
  if (lo is not None and lo<0) or (hi is not None and hi<0) or (lo is not None and hi is not None and lo>hi): raise ValueError()
 except (ValueError,TypeError): raise ValueError("invalid budget")
 f={"full_name":clean(data.get("full_name"),120),"phone":clean(data.get("phone"),40),"email":clean(data.get("email"),160),"buyer_type":clean(data.get("buyer_type"),80),"property_type":clean(data.get("property_type"),80),"preferred_area":clean(data.get("preferred_area"),120),"budget_min":lo,"budget_max":hi,"purchase_timeline":clean(data.get("purchase_timeline"),120),"message":clean(data.get("message"),3000),"source_name":source,"source_url":clean(data.get("source_url"),1000),"external_id":clean(data.get("external_id"),180) or None,"consent_to_contact":1 if data.get("consent_to_contact") in (True,1,"1","yes","on") else 0}
 score,priority,reasons=score_lead(f)
 with connect() as db:
  if f["external_id"]:
   old=db.execute("SELECT id,priority FROM leads WHERE source_name=? AND external_id=?",(source,f["external_id"])).fetchone()
   if old:return old["id"],False,old["priority"]
  cur=db.execute("""INSERT INTO leads(full_name,phone,email,buyer_type,property_type,preferred_area,budget_min,budget_max,purchase_timeline,message,source_name,source_url,external_id,consent_to_contact,score,priority,score_reasons) VALUES(:full_name,:phone,:email,:buyer_type,:property_type,:preferred_area,:budget_min,:budget_max,:purchase_timeline,:message,:source_name,:source_url,:external_id,:consent_to_contact,:score,:priority,:reasons)""",{**f,"score":score,"priority":priority,"reasons":json.dumps(reasons,ensure_ascii=False)})
  lid=cur.lastrowid;match_projects(db,lid,f)
  if priority=="hot":db.execute("INSERT INTO notifications(lead_id,title,body) VALUES(?,?,?)",(lid,"নতুন Hot Buyer Lead",f"{f['buyer_type'] or f['property_type']} · {f['preferred_area']}"))
 return lid,True,priority
@app.get("/api/projects")
@require_admin
def api_projects():
 with connect() as db: return jsonify([dict(x) for x in db.execute("SELECT * FROM projects ORDER BY created_at DESC")])
@app.post("/api/projects")
@require_admin
def api_add_project():
 d=request.get_json(silent=True) or {};name,typ,area=clean(d.get("name"),120),clean(d.get("property_type"),80),clean(d.get("area"),120)
 try:
  lo=float(d["budget_min"]) if d.get("budget_min") not in (None,"") else None;hi=float(d["budget_max"]) if d.get("budget_max") not in (None,"") else None
  if not all((name,typ,area)) or (lo is not None and lo<0) or (hi is not None and hi<0) or (lo is not None and hi is not None and lo>hi):raise ValueError()
 except (ValueError,TypeError):return jsonify(error="invalid project values"),400
 with connect() as db:cur=db.execute("INSERT INTO projects(name,property_type,area,budget_min,budget_max,description) VALUES(?,?,?,?,?,?)",(name,typ,area,lo,hi,clean(d.get("description"),2000)))
 return jsonify(id=cur.lastrowid,message="project created"),201
@app.get("/api/leads")
@require_admin
def api_leads():
 p=request.args.get("priority");q="SELECT * FROM leads";args=[]
 if p in ("hot","warm","cold"):q+=" WHERE priority=?";args.append(p)
 q+=" ORDER BY score DESC,created_at DESC LIMIT 300"
 with connect() as db:
  rows=db.execute(q,args).fetchall();out=[]
  for r in rows:
   x=dict(r);x["project_matches"]=[dict(z) for z in db.execute("SELECT p.id,p.name,lp.match_score FROM lead_projects lp JOIN projects p ON p.id=lp.project_id WHERE lp.lead_id=? ORDER BY lp.match_score DESC",(r["id"],))];out.append(x)
 return jsonify(out)
@app.post("/api/leads")
@require_admin
def api_add_lead():
 d=request.get_json(silent=True) or {};source=clean(d.get("source_name"),80)
 if not source:return jsonify(error="source_name is required"),400
 try:lid,created,priority=save_lead(d,source)
 except ValueError as e:return jsonify(error=str(e)),400
 return jsonify(id=lid,created=created,priority=priority),201 if created else 200
def google_lead_to_record(payload):
 cols={}
 for item in payload.get("user_column_data",[]) or []:
  key=clean(item.get("column_id"),80).upper()
  val=clean(item.get("string_value"),1000)
  if key and val: cols[key]=val
 def pick(*keys):
  for key in keys:
   if cols.get(key): return cols[key]
  return ""
 full=pick("FULL_NAME")
 if not full: full=" ".join(x for x in (pick("FIRST_NAME"),pick("LAST_NAME")) if x)
 consent=pick("CONTACT_CONSENT","CONSENT_TO_CONTACT","CONTACT_PERMISSION").casefold() in ("yes","true","1","agree","i agree")
 return {"full_name":full,"phone":pick("PHONE_NUMBER","PHONE_NUMBER_VERIFIED"),"email":pick("EMAIL","WORK_EMAIL"),"property_type":pick("PROPERTY_TYPE","CATEGORY"),"buyer_type":pick("CATEGORY","SERVICE"),"preferred_area":pick("PREFERRED_LOCATION","PROPERTY_COMMUNITY"),"purchase_timeline":pick("PURCHASE_TIMELINE","NEXT_PLANNED_PURCHASE"),"message":"Google Ads lead form · "+clean(payload.get("lead_source"),80),"external_id":clean(payload.get("lead_id"),180) or None,"consent_to_contact":consent}

def verify_meta_signature(raw, signature):
 secret=os.getenv("META_APP_SECRET","")
 if not secret or not signature.startswith("sha256="): return False
 expected="sha256="+hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()
 return hmac.compare_digest(expected,signature)

def fetch_meta_lead(lead_id):
 token=os.getenv("META_PAGE_ACCESS_TOKEN","")
 if not token: raise RuntimeError("Meta Page access token is not configured")
 version=os.getenv("META_GRAPH_API_VERSION","v24.0")
 query=urllib.parse.urlencode({"fields":"id,created_time,field_data","access_token":token})
 url=f"https://graph.facebook.com/{version}/{urllib.parse.quote(lead_id)}?{query}"
 req=urllib.request.Request(url,headers={"Accept":"application/json"})
 with urllib.request.urlopen(req,timeout=15) as response: payload=json.loads(response.read().decode("utf-8"))
 fields={}
 for item in payload.get("field_data",[]) or []:
  name=clean(item.get("name"),80).casefold()
  values=item.get("values") or []
  if name and values: fields[name]=clean(values[0],1000)
 consent=fields.get("contact_consent",fields.get("consent_to_contact","")).casefold() in ("yes","true","1","agree","i agree")
 return {"full_name":fields.get("full_name",""),"phone":fields.get("phone_number",""),"email":fields.get("email",""),"property_type":fields.get("property_type",""),"buyer_type":fields.get("buyer_type",""),"preferred_area":fields.get("preferred_area",fields.get("location","")),"purchase_timeline":fields.get("purchase_timeline",""),"message":"Meta Lead Ads","external_id":lead_id,"consent_to_contact":consent}

@app.route("/api/webhooks/meta",methods=["GET","POST"])
def meta_webhook():
 if request.method=="GET":
  verify=os.getenv("META_VERIFY_TOKEN","")
  if request.args.get("hub.mode")=="subscribe" and verify and hmac.compare_digest(request.args.get("hub.verify_token",""),verify):
   return request.args.get("hub.challenge",""),200,{"Content-Type":"text/plain"}
  return "Forbidden",403
 raw=request.get_data(cache=True)
 if not verify_meta_signature(raw,request.headers.get("X-Hub-Signature-256","")): return jsonify(error="invalid signature"),401
 try: payload=json.loads(raw.decode("utf-8"))
 except (ValueError,UnicodeDecodeError): return jsonify(error="invalid JSON"),400
 if payload.get("object")!="page": return jsonify(status="ignored"),200
 try:
  for entry in payload.get("entry",[]) or []:
   for change in entry.get("changes",[]) or []:
    value=change.get("value",{}) or {}
    if change.get("field")!="leadgen" or not value.get("leadgen_id"): continue
    lead_id=clean(value.get("leadgen_id"),180)
    data=fetch_meta_lead(lead_id)
    save_lead(data,"meta")
 except (RuntimeError,urllib.error.URLError,ValueError,KeyError) as exc:
  app.logger.exception("Meta lead webhook processing failed")
  return jsonify(error="lead retrieval temporarily failed"),502
 return jsonify(status="received"),200

@app.post("/api/webhooks/google")
def google_webhook():
 secret=os.getenv("GOOGLE_LEAD_WEBHOOK_SECRET","")
 payload=request.get_json(silent=True) or {}
 if not secret or not hmac.compare_digest(clean(payload.get("google_key"),500),secret):
  return jsonify(message="Invalid Google webhook key"),401
 if payload.get("is_test") is True: return jsonify({}),200
 try:
  data=google_lead_to_record(payload)
  save_lead(data,"google")
 except (ValueError,TypeError):
  return jsonify(message="Invalid lead payload"),400
 return jsonify({}),200

@app.post("/api/webhooks/own-form")
def own_form_webhook():
 secret=os.getenv("WEBHOOK_SECRET","")
 if not secret or not hmac.compare_digest(request.headers.get("X-Webhook-Secret",""),secret):return jsonify(error="unauthorized"),401
 try:lid,created,priority=save_lead(request.get_json(silent=True) or {},"own-form")
 except ValueError as e:return jsonify(error=str(e)),400
 return jsonify(id=lid,created=created,priority=priority),201 if created else 200
@app.get("/api/notifications")
@require_admin
def api_notifications():
 with connect() as db:return jsonify([dict(x) for x in db.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 100")])

@app.get("/connections")
@require_login
def connections_page():
    base = request.url_root.rstrip("/")
    meta_ready = all(os.getenv(k, "") for k in ("META_VERIFY_TOKEN", "META_APP_SECRET", "META_PAGE_ACCESS_TOKEN"))
    google_ready = bool(os.getenv("GOOGLE_LEAD_WEBHOOK_SECRET", ""))
    own_ready = bool(os.getenv("WEBHOOK_SECRET", ""))
    return render_template(
        "connections.html",
        callback_base=base,
        meta_ready=meta_ready,
        google_ready=google_ready,
        own_ready=own_ready,
        https=request.is_secure,
        meta_app_id=bool(os.getenv("META_APP_ID", "")),
    )

@app.get("/notifications")
@require_login
def notifications_page():
 with connect() as db: rows=db.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 200").fetchall()
 return render_template("notifications.html",notifications=rows)
@app.post("/notifications/<int:notification_id>/read")
@require_login
def mark_notification_read(notification_id):
 if not csrf_ok(): return "Invalid CSRF token",400
 with connect() as db: db.execute("UPDATE notifications SET is_read=1 WHERE id=?",(notification_id,))
 return redirect("/notifications")
@app.post("/notifications/read-all")
@require_login
def mark_all_notifications_read():
 if not csrf_ok(): return "Invalid CSRF token",400
 with connect() as db: db.execute("UPDATE notifications SET is_read=1 WHERE is_read=0")
 return redirect("/notifications")
@app.route("/leads/new",methods=["GET","POST"])
@require_login
def new_lead_page():
 if request.method=="POST":
  if not csrf_ok(): return "Invalid CSRF token",400
  try:
   data=request.form.to_dict()
   data["consent_to_contact"]="1" if request.form.get("consent_to_contact") else "0"
   lid,created,priority=save_lead(data,"manual")
   flash("নতুন লিড সংরক্ষণ হয়েছে।","success")
   return redirect("/leads")
  except ValueError:
   flash("বাজেটের তথ্য সঠিক নয়।","error")
 return render_template("lead_form_admin.html")

@app.get("/leads")
@require_login
def leads_page():
 p=request.args.get("priority");q="SELECT * FROM leads";args=[]
 if p in ("hot","warm","cold"):q+=" WHERE priority=?";args.append(p)
 q+=" ORDER BY score DESC,created_at DESC LIMIT 300"
 with connect() as db:rows=db.execute(q,args).fetchall()
 return render_template("leads.html",leads=rows)
@app.route("/lead-form",methods=["GET","POST"])
def lead_form():
 if request.method=="POST":
  if not csrf_ok() or request.form.get("website"): return "Invalid form submission",400
  if not request.form.get("consent_to_contact"):flash("যোগাযোগের সম্মতি দিতে হবে।","error");return redirect("/lead-form")
  try:save_lead(request.form.to_dict(),"own-form");flash("ধন্যবাদ। আপনার তথ্য জমা হয়েছে।","success");return redirect("/lead-form")
  except ValueError:flash("বাজেটের তথ্য সঠিক নয়।","error")
 return render_template("lead_form.html")
if __name__=="__main__":app.run(host=os.getenv("HOST","127.0.0.1"),port=int(os.getenv("PORT","5000")))
