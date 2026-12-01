import os,sqlite3
from pathlib import Path
from contextlib import contextmanager
SCHEMA="""PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS projects(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT NOT NULL,property_type TEXT NOT NULL,area TEXT NOT NULL,budget_min REAL,budget_max REAL,size_sqft INTEGER,description TEXT DEFAULT '',status TEXT NOT NULL DEFAULT 'active',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS leads(id INTEGER PRIMARY KEY AUTOINCREMENT,full_name TEXT DEFAULT '',phone TEXT DEFAULT '',email TEXT DEFAULT '',buyer_type TEXT DEFAULT '',property_type TEXT DEFAULT '',preferred_area TEXT DEFAULT '',budget_min REAL,budget_max REAL,purchase_timeline TEXT DEFAULT '',message TEXT DEFAULT '',source_name TEXT NOT NULL,source_url TEXT DEFAULT '',external_id TEXT,consent_to_contact INTEGER NOT NULL DEFAULT 0,score INTEGER NOT NULL DEFAULT 0,priority TEXT NOT NULL DEFAULT 'cold',score_reasons TEXT DEFAULT '',created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,UNIQUE(source_name,external_id));
CREATE TABLE IF NOT EXISTS lead_projects(lead_id INTEGER NOT NULL REFERENCES leads(id) ON DELETE CASCADE,project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,match_score INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(lead_id,project_id));
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,lead_id INTEGER REFERENCES leads(id) ON DELETE CASCADE,title TEXT NOT NULL,body TEXT NOT NULL,is_read INTEGER NOT NULL DEFAULT 0,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS idx_leads_priority_score ON leads(priority,score DESC);
CREATE INDEX IF NOT EXISTS idx_leads_created ON leads(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_notifications_unread ON notifications(is_read,created_at DESC);"""
@contextmanager
def connect():
 path=os.getenv("DATABASE_PATH","instance/leads.db");Path(path).parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(path,timeout=15);c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA busy_timeout=15000")
 try:
  yield c
  c.commit()
 except Exception:
  c.rollback()
  raise
 finally:c.close()
def init_db():
 with connect() as c:c.executescript(SCHEMA)
