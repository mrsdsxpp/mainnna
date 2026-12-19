"""KINETRA Phase 02: isolated SQLite queue spike, not the application. Python 3.11+."""
from __future__ import annotations
import contextlib, hashlib, json, os, pathlib, sqlite3, subprocess, sys, tempfile, time, unittest, uuid, platform

def connect(path):
    c = sqlite3.connect(path, timeout=5, isolation_level=None)
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA synchronous=FULL")
    return c

@contextlib.contextmanager
def tx(c):
    c.execute("BEGIN IMMEDIATE")
    try:
        yield
        c.commit()
    except BaseException:
        c.rollback()
        raise

def init(c):
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
    CREATE TABLE job(id TEXT PRIMARY KEY, key TEXT UNIQUE NOT NULL, state TEXT NOT NULL,
      lease_epoch INTEGER NOT NULL DEFAULT 0, lease_until_ms INTEGER NOT NULL DEFAULT 0,
      not_before_ms INTEGER NOT NULL DEFAULT 0, cancel_requested INTEGER NOT NULL DEFAULT 0);
    CREATE TABLE edge(parent TEXT REFERENCES job(id), child TEXT REFERENCES job(id),PRIMARY KEY(parent,child));
    CREATE TABLE artifact(job_id TEXT PRIMARY KEY REFERENCES job(id),path TEXT UNIQUE,sha256 TEXT);
    """)

def add(c,key):
    with tx(c):
        c.execute("INSERT INTO job(id,key,state) VALUES(?,?,'queued') ON CONFLICT(key) DO NOTHING",(str(uuid.uuid4()),key))
        return c.execute("SELECT id FROM job WHERE key=?",(key,)).fetchone()[0]

def claim(c,now,ttl=30_000):
    with tx(c):
        row=c.execute("""SELECT j.id FROM job j WHERE
            ((j.state='queued' AND j.not_before_ms<=?) OR (j.state='running' AND j.lease_until_ms<=?))
            AND j.cancel_requested=0 AND NOT EXISTS(SELECT 1 FROM edge e JOIN job p ON p.id=e.parent
              WHERE e.child=j.id AND p.state!='succeeded') ORDER BY j.rowid LIMIT 1""",(now,now)).fetchone()
        if not row: return None
        c.execute("UPDATE job SET state='running',lease_epoch=lease_epoch+1,lease_until_ms=? WHERE id=?",(now+ttl,row[0]))
        return row[0],c.execute("SELECT lease_epoch FROM job WHERE id=?",row).fetchone()[0]

def publish(c,job,epoch,now,path):
    digest=hashlib.sha256(path.read_bytes()).hexdigest() # tiny fixture; real media must be streamed
    with tx(c):
        n=c.execute("""UPDATE job SET state='succeeded' WHERE id=? AND lease_epoch=?
          AND state='running' AND cancel_requested=0 AND lease_until_ms>?""",(job,epoch,now)).rowcount
        if n!=1: return False
        c.execute("INSERT INTO artifact VALUES (?,?,?)",(job,path.name,digest))
    return True

def write_blob(root,job,epoch):
    unique=uuid.uuid4().hex; p=root/f"{job}-{epoch}-{unique}.bin"
    with p.open('xb') as f:
        f.write(b'bounded synthetic fixture');f.flush();os.fsync(f.fileno())
    # Environment-specific directory fsync / power loss behavior is not established by this probe.
    return p

def child_worker(root,action):
    c=connect(root/'q.db')
    owned=claim(c,100)
    if action=='claim':
        print(json.dumps(owned));return
    if not owned: sys.exit(71)
    a=write_blob(root,*owned)
    if action=='before_commit':os._exit(73)
    if not publish(c,*owned,101,a):sys.exit(72)
    os._exit(74)

class FlowChecks(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=pathlib.Path(self.temp.name)
        self.c=connect(self.root/'q.db');init(self.c)
    def tearDown(self):
        self.c.close();self.temp.cleanup()
    def sub(self,action):
        return subprocess.Popen([sys.executable,__file__,'worker',str(self.root),action],stdout=subprocess.PIPE,text=True)
    def crash(self,action,code):
        proc=self.sub(action);proc.communicate(timeout=10);self.assertEqual(proc.returncode,code)
    def test_submit_dedup(self):
        self.assertEqual(add(self.c,'A'),add(self.c,'A'))
        self.assertEqual(1,self.c.execute("SELECT count(*) FROM job").fetchone()[0])
    def test_concurrent_claim(self):
        add(self.c,'A');procs=[self.sub('claim') for _ in range(6)]
        results=[json.loads(p.communicate(timeout=10)[0]) for p in procs]
        self.assertTrue(all(p.returncode==0 for p in procs))
        self.assertEqual(1,sum(bool(r) for r in results))
    def test_crash_before_commit_and_fence(self):
        job=add(self.c,'A');self.crash('before_commit',73)
        self.assertEqual([],self.c.execute("SELECT * FROM artifact").fetchall())
        old=next(self.root.glob('*.bin'))
        self.assertIsNone(claim(self.c,101))
        self.assertFalse(publish(self.c,job,1,30100,old)) # exactly expired, before takeover
        new=claim(self.c,30100);self.assertEqual(new,(job,2))
        self.assertFalse(publish(self.c,job,1,30101,old)) # expired epoch after takeover
        self.assertTrue(publish(self.c,*new,30102,write_blob(self.root,*new)))
        self.assertEqual(1,self.c.execute("SELECT count(*) FROM artifact").fetchone()[0])
    def test_crash_after_commit_and_integrity(self):
        job=add(self.c,'A');self.crash('after_commit',74)
        self.assertIsNone(claim(self.c,1000000))
        file,digest=self.c.execute("SELECT path,sha256 FROM artifact WHERE job_id=?",(job,)).fetchone()
        self.assertEqual(digest,hashlib.sha256((self.root/file).read_bytes()).hexdigest())
        self.assertEqual('ok',self.c.execute('PRAGMA integrity_check').fetchone()[0])
    def test_dependencies_and_backoff(self):
        child=add(self.c,'child');parent=add(self.c,'parent')
        self.c.execute('INSERT INTO edge VALUES(?,?)',(parent,child))
        self.c.execute('UPDATE job SET not_before_ms=500 WHERE id=?',(parent,))
        self.assertIsNone(claim(self.c,499))
        j=claim(self.c,500);self.assertEqual(parent,j[0]);self.assertTrue(publish(self.c,*j,501,write_blob(self.root,*j)))
        self.assertEqual(child,claim(self.c,502)[0])
    def test_cancel_prevents_visibility(self):
        job=add(self.c,'A');j=claim(self.c,100);self.c.execute("UPDATE job SET cancel_requested=1 WHERE id=?",(job,))
        self.assertFalse(publish(self.c,*j,101,write_blob(self.root,*j)))
        self.assertEqual([],self.c.execute('SELECT * FROM artifact').fetchall())
        self.assertIsNone(claim(self.c,999999))

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='worker':
        child_worker(pathlib.Path(sys.argv[2]),sys.argv[3])
    else:
        print('Flow spike; Python',platform.python_version(),'SQLite',sqlite3.sqlite_version,platform.system(),flush=True)
        unittest.main(verbosity=2)
