import hmac
import json
import os
from functools import wraps
from flask import Flask, jsonify, request
from dotenv import load_dotenv
from .db import connect, init_db
from .scoring import score_lead

load_dotenv()
app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
init_db()

def require_admin(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        expected = os.getenv("ADMIN_API_TOKEN", "")
        supplied = request.headers.get("Authorization", "")
        if not expected or not hmac.compare_digest(supplied, f"Bearer {expected}"):
            return jsonify({"error": "unauthorized"}), 401
        return fn(*args, **kwargs)
    return wrapper

def clean(value, limit=500):
    return str(value or "").strip()[:limit]

@app.get("/health")
def health():
    return jsonify({"status": "ok", "service": "auto-real-estate-lead-hunter"})

@app.get("/api/projects")
@require_admin
def list_projects():
    with connect() as db:
        rows = db.execute("SELECT * FROM projects ORDER BY created_at DESC").fetchall()
    return jsonify([dict(row) for row in rows])

@app.post("/api/projects")
@require_admin
def create_project():
    data = request.get_json(silent=True) or {}
    name, ptype, area = clean(data.get("name"), 120), clean(data.get("property_type"), 80), clean(data.get("area"), 120)
    if not all((name, ptype, area)):
        return jsonify({"error": "name, property_type and area are required"}), 400
    with connect() as db:
        cur = db.execute(
            "INSERT INTO projects(name,property_type,area,budget_min,budget_max,size_sqft,description) VALUES(?,?,?,?,?,?,?)",
            (name, ptype, area, data.get("budget_min"), data.get("budget_max"), data.get("size_sqft"), clean(data.get("description"), 2000))
        )
        project_id = cur.lastrowid
    return jsonify({"id": project_id, "message": "project created"}), 201

def save_lead(data, source_name):
    fields = {
        "full_name": clean(data.get("full_name"), 120),
        "phone": clean(data.get("phone"), 40),
        "email": clean(data.get("email"), 160),
        "buyer_type": clean(data.get("buyer_type"), 80),
        "property_type": clean(data.get("property_type"), 80),
        "preferred_area": clean(data.get("preferred_area"), 120),
        "budget_min": data.get("budget_min"),
        "budget_max": data.get("budget_max"),
        "purchase_timeline": clean(data.get("purchase_timeline"), 120),
        "message": clean(data.get("message"), 3000),
        "source_name": source_name,
        "source_url": clean(data.get("source_url"), 1000),
        "external_id": clean(data.get("external_id"), 180),
        "consent_to_contact": 1 if data.get("consent_to_contact") else 0,
    }
    score, priority, reasons = score_lead(fields)
    with connect() as db:
        if fields["external_id"]:
            existing = db.execute("SELECT id FROM leads WHERE source_name=? AND external_id=?", (source_name, fields["external_id"])).fetchone()
            if existing:
                return existing["id"], False, priority
        cur = db.execute("""
            INSERT INTO leads(full_name,phone,email,buyer_type,property_type,preferred_area,budget_min,budget_max,
            purchase_timeline,message,source_name,source_url,external_id,consent_to_contact,score,priority,score_reasons)
            VALUES(:full_name,:phone,:email,:buyer_type,:property_type,:preferred_area,:budget_min,:budget_max,
            :purchase_timeline,:message,:source_name,:source_url,:external_id,:consent_to_contact,:score,:priority,:reasons)
        """, {**fields, "score": score, "priority": priority, "reasons": json.dumps(reasons)})
        lead_id = cur.lastrowid
        if priority == "hot":
            db.execute("INSERT INTO notifications(lead_id,title,body) VALUES(?,?,?)",
                       (lead_id, "New hot buyer lead", f"{fields['buyer_type'] or fields['property_type']} · {fields['preferred_area']}"))
    return lead_id, True, priority

@app.get("/api/leads")
@require_admin
def list_leads():
    priority = request.args.get("priority")
    query = "SELECT * FROM leads"
    params = []
    if priority in ("hot", "warm", "cold"):
        query += " WHERE priority=?"
        params.append(priority)
    query += " ORDER BY score DESC, created_at DESC LIMIT 300"
    with connect() as db:
        rows = db.execute(query, params).fetchall()
    return jsonify([dict(row) for row in rows])

@app.post("/api/leads")
@require_admin
def manual_lead():
    data = request.get_json(silent=True) or {}
    if not clean(data.get("source_name")):
        return jsonify({"error": "source_name is required"}), 400
    lead_id, created, priority = save_lead(data, clean(data.get("source_name"), 80))
    return jsonify({"id": lead_id, "created": created, "priority": priority}), 201 if created else 200

@app.post("/api/webhooks/<provider>")
def provider_webhook(provider):
    expected = os.getenv("WEBHOOK_SECRET", "")
    supplied = request.headers.get("X-Webhook-Secret", "")
    if not expected or not hmac.compare_digest(supplied, expected):
        return jsonify({"error": "unauthorized"}), 401
    if provider not in ("meta", "google", "own-form"):
        return jsonify({"error": "unsupported provider"}), 404
    data = request.get_json(silent=True) or {}
    lead_id, created, priority = save_lead(data, provider)
    return jsonify({"id": lead_id, "created": created, "priority": priority}), 201 if created else 200

@app.get("/api/notifications")
@require_admin
def list_notifications():
    with connect() as db:
        rows = db.execute("SELECT * FROM notifications ORDER BY created_at DESC LIMIT 100").fetchall()
    return jsonify([dict(row) for row in rows])

if __name__ == "__main__":
    app.run(host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "5000")))
