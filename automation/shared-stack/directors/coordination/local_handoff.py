"""Local SQLite coordination queue for ASERI shared-stack preview.

Requires Python 3.11+. No network, model calls, publishing or paid actions.
All callers must point at the same durable SQLite database on a local filesystem.
"""
import argparse
import json
import sqlite3
import time
import uuid

SCHEMA = """CREATE TABLE IF NOT EXISTS jobs (
 id TEXT PRIMARY KEY, business TEXT NOT NULL, director TEXT NOT NULL,
 payload TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'queued',
 owner TEXT, token TEXT, expires REAL, result TEXT
)"""

def connect(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    db.execute(SCHEMA)
    return db

def validate_job_id(job_id):
    """Reject accidental padding without changing an existing job's identity."""
    if not isinstance(job_id, str) or not job_id or job_id != job_id.strip():
        raise ValueError('job ID must be nonempty text without surrounding whitespace')

def enqueue(db, job_id, business, director, payload):
    validate_job_id(job_id)
    if business not in ('AEONOMY', 'Aseri Systems'):
        raise ValueError('unknown business')
    if director not in ('operations','technology','marketing','sales','finance'):
        raise ValueError('unknown director')
    encoded = json.dumps(payload, sort_keys=True)
    with db:
        db.execute("INSERT OR IGNORE INTO jobs(id,business,director,payload) VALUES(?,?,?,?)",
                   (job_id,business,director,encoded))
        row = db.execute("SELECT business,director,payload FROM jobs WHERE id=?", (job_id,)).fetchone()
        if tuple(row) != (business,director,encoded):
            raise ValueError('job id already exists with different content')

def claim(db, owner, director, seconds=300, *, business=None):
    if business is not None and business not in ('AEONOMY', 'Aseri Systems'):
        raise ValueError('unknown business')
    if not owner or not 1 <= seconds <= 3600:
        raise ValueError('invalid owner or lease duration')
    token = uuid.uuid4().hex
    with db:
        db.execute('BEGIN IMMEDIATE')
        now = time.time()
        row = db.execute("""SELECT id FROM jobs WHERE director=? AND state='queued'
                          AND (? IS NULL OR business=?) ORDER BY rowid LIMIT 1""", (director, business, business)).fetchone()
        if row is None:
            return None
        db.execute("""UPDATE jobs SET state='claimed',owner=?,token=?,expires=?
                      WHERE id=?""", (owner,token,now+seconds,row['id']))
        return dict(db.execute('SELECT * FROM jobs WHERE id=?',(row['id'],)).fetchone())

def complete(db, job_id, token, result):
    with db:
        db.execute('BEGIN IMMEDIATE')
        cur = db.execute("""UPDATE jobs SET state='done',result=?,token=NULL,expires=NULL
                           WHERE id=? AND state='claimed' AND token=? AND expires>=?""",
                         (json.dumps(result),job_id,token,time.time()))
        if cur.rowcount != 1:
            raise ValueError('invalid or expired claim; manual review required')

def expired(db):
    # Never retry an expired job automatically: external effects may already have occurred.
    return [dict(r) for r in db.execute(
        "SELECT id,business,director,owner,expires FROM jobs WHERE state='claimed' AND expires<?",
        (time.time(),))]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--db',required=True)
    sub=p.add_subparsers(dest='cmd',required=True)
    add=sub.add_parser('enqueue')
    for x in ('id','business','director','payload'): add.add_argument(x)
    get=sub.add_parser('claim')
    get.add_argument('owner'); get.add_argument('director')
    get.add_argument('--seconds',type=int,default=300)
    done=sub.add_parser('complete')
    for x in ('id','token','result'): done.add_argument(x)
    sub.add_parser('expired')
    a=p.parse_args()
    db=connect(a.db)
    try:
        if a.cmd=='enqueue':
            enqueue(db,a.id,a.business,a.director,json.loads(a.payload))
            out={'id':a.id,'registered':True}
        elif a.cmd=='claim': out=claim(db,a.owner,a.director,a.seconds)
        elif a.cmd=='complete':
            complete(db,a.id,a.token,json.loads(a.result)); out={'id':a.id,'done':True}
        else: out=expired(db)
        print(json.dumps(out))
    finally: db.close()

if __name__=='__main__':
    main()
