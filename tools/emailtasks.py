#!/usr/bin/env python3
"""Tiny SQLite task list for customer emails forwarded to froitag@agentmail.to.

Usage:
  emailtasks.py add --from ADDR --subject S [--customer C] [--received ISO] [--message-id ID] [--body-file F | --body TEXT] [--summary TEXT]
  emailtasks.py list [--status todo|doing|done|wontdo|all]
  emailtasks.py show ID
  emailtasks.py status ID todo|doing|done|wontdo
  emailtasks.py note ID TEXT
"""
import argparse, datetime as dt, os, sqlite3, sys

DB = os.environ.get("EMAILTASKS_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "emailtasks.db"))
STATUSES = ("todo", "doing", "done", "wontdo")

def now():
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS tasks(
      id INTEGER PRIMARY KEY,
      message_id TEXT UNIQUE,
      received_at TEXT,
      sender TEXT,
      customer TEXT,
      subject TEXT,
      summary TEXT,
      body TEXT,
      status TEXT NOT NULL DEFAULT 'todo',
      created_at TEXT NOT NULL,
      updated_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS notes(
      id INTEGER PRIMARY KEY,
      task_id INTEGER NOT NULL REFERENCES tasks(id),
      created_at TEXT NOT NULL,
      text TEXT NOT NULL);
    """)
    return c

def get(c, tid):
    r = c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not r:
        sys.exit(f"no task {tid}")
    return r

def main():
    p = argparse.ArgumentParser()
    s = p.add_subparsers(dest="cmd", required=True)
    a = s.add_parser("add")
    a.add_argument("--from", dest="sender", required=True)
    a.add_argument("--subject", required=True)
    a.add_argument("--customer")
    a.add_argument("--received")
    a.add_argument("--message-id")
    a.add_argument("--summary")
    g = a.add_mutually_exclusive_group()
    g.add_argument("--body")
    g.add_argument("--body-file")
    l = s.add_parser("list"); l.add_argument("--status", default="open")
    sh = s.add_parser("show"); sh.add_argument("id", type=int)
    st = s.add_parser("status"); st.add_argument("id", type=int); st.add_argument("value", choices=STATUSES)
    n = s.add_parser("note"); n.add_argument("id", type=int); n.add_argument("text")
    x = p.parse_args()
    c = db()

    if x.cmd == "add":
        body = x.body
        if x.body_file:
            with open(x.body_file, encoding="utf-8", errors="replace") as f:
                body = f.read()
        if x.message_id:
            r = c.execute("SELECT id FROM tasks WHERE message_id=?", (x.message_id,)).fetchone()
            if r:
                print(f"duplicate: already task #{r['id']}"); return
        t = now()
        cur = c.execute("INSERT INTO tasks(message_id,received_at,sender,customer,subject,summary,body,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,'todo',?,?)",
                        (x.message_id, x.received or t, x.sender, x.customer, x.subject, x.summary, body, t, t))
        c.commit(); print(f"added task #{cur.lastrowid}")
    elif x.cmd == "list":
        if x.status == "all":
            rows = c.execute("SELECT * FROM tasks ORDER BY id").fetchall()
        elif x.status == "open":
            rows = c.execute("SELECT * FROM tasks WHERE status IN ('todo','doing') ORDER BY id").fetchall()
        else:
            rows = c.execute("SELECT * FROM tasks WHERE status=? ORDER BY id", (x.status,)).fetchall()
        if not rows:
            print("(no tasks)")
        for r in rows:
            nn = c.execute("SELECT COUNT(*) FROM notes WHERE task_id=?", (r["id"],)).fetchone()[0]
            print(f"#{r['id']} [{r['status']}] {r['received_at'][:10]} {r['customer'] or r['sender']} — {r['subject']}" + (f" ({nn} notes)" if nn else ""))
    elif x.cmd == "show":
        r = get(c, x.id)
        for k in ("id","status","received_at","sender","customer","subject","summary","message_id","updated_at"):
            print(f"{k}: {r[k]}")
        print("--- body ---"); print(r["body"] or "")
        print("--- notes ---")
        for nr in c.execute("SELECT * FROM notes WHERE task_id=? ORDER BY id", (x.id,)):
            print(f"{nr['created_at']}: {nr['text']}")
    elif x.cmd == "status":
        get(c, x.id)
        c.execute("UPDATE tasks SET status=?, updated_at=? WHERE id=?", (x.value, now(), x.id)); c.commit()
        print(f"task #{x.id} -> {x.value}")
    elif x.cmd == "note":
        get(c, x.id)
        t = now()
        c.execute("INSERT INTO notes(task_id,created_at,text) VALUES(?,?,?)", (x.id, t, x.text))
        c.execute("UPDATE tasks SET updated_at=? WHERE id=?", (t, x.id)); c.commit()
        print(f"note added to #{x.id}")

if __name__ == "__main__":
    main()
