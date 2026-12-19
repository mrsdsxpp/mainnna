"""Executable Phase 02 contract/DDL spike. Stdlib only; no external data, SQL services or network."""
import hashlib
import json
import sqlite3
import sys
import tempfile
import uuid
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
K = set("ClipSpec CaptionSpec MotionSpec RenderSpec WorkflowSpec".split())

def uid(value):
    try:
        return isinstance(value, str) and str(uuid.UUID(value)) == value
    except (ValueError, TypeError, AttributeError):
        return False

def valid_envelope(s):
    if not isinstance(s, dict) or set(s) != {"kind", "id", "revision", "schema_version", "payload"}:
        return False
    return (s["kind"] in K and type(s["schema_version"]) is int and s["schema_version"] == 1
            and type(s["revision"]) is int and s["revision"] > 0
            and isinstance(s["payload"], dict) and uid(s["id"]))

def frame_count(duration_ms, p, q):
    if min(duration_ms,p,q)<=0 or not all(type(x) is int for x in (duration_ms,p,q)): raise ValueError("range")
    return (duration_ms*p + 1000*q - 1)//(1000*q)

def stable_id(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "urn:kinetra:fixture:" + s))

def encoded(s):
    return json.dumps(s, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def db_open(p):
    db=sqlite3.connect(p)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=1000")
    db.execute("PRAGMA synchronous=FULL")
    return db

def assert_sql_fail(db, sql, args, text):
    try:
        with db: db.execute(sql,args)
    except sqlite3.IntegrityError as e:
        assert text in str(e), str(e)
        return
    raise AssertionError("constraint unexpectedly allowed invalid state")

def main():
    checks=[]
    samples=json.loads((ROOT/"samples.json").read_text())
    assert len(samples)==len(K) and {s["kind"] for s in samples}==K and all(map(valid_envelope,samples))
    bad=dict(samples[0],revision=True); assert not valid_envelope(bad)
    assert not valid_envelope(dict(samples[0],id="bad-id"))
    checks.append("five_envelopes_reject_bool_revision")
    clip=next(i for i in samples if i["kind"]=="ClipSpec")["payload"]
    duration=clip["end_ms"]-clip["start_ms"]; assert duration==1001
    assert frame_count(duration,30,1)==31 and round(Fraction(31*48000,30))==49600
    assert frame_count(2002,30000,1001)==60 and frame_count(1000,60,1)==60
    checks.append("exclusive_ms_cfr_rational_and_audio_clock")
    assert (Fraction(180000,90000)-Fraction(8000,4000))*1000000==0
    assert Fraction(108000-90000,90000)*1000000==200000
    checks.append("preserve_common_epoch_and_track_offset")
    specs={s["kind"]:s for s in samples}; cap=specs["CaptionSpec"]["payload"]
    assert cap["clock"]=="clip" and all(0<=c["start_ms"]<c["end_ms"]<=duration for c in cap["cues"])
    assert cap["cues"][0]["words"] is None
    checks.append("cue_source_mapping_and_no_fabricated_words")
    flow=specs["WorkflowSpec"]["payload"]
    done=set()
    for node in flow["nodes"]:
        assert node["key"] not in done and set(node["after"])<=done; done.add(node["key"])
    checks.append("fixture_workflow_is_ordered_dag")
    with tempfile.TemporaryDirectory() as td:
        db=db_open(Path(td)/"test.sqlite")
        assert db.execute("pragma journal_mode=WAL").fetchone()[0]=="wal"
        db.executescript((ROOT/"0001_init.sql").read_text())
        assert db.execute("pragma user_version").fetchone()==(1,)
        checks.append("fresh_migration_with_wal")
        project,other=stable_id("a"),stable_id("b")
        with db:
            for p in (project,other): db.execute("insert into projects(id,title,locale,created_ms) values(?,?,?,?)",(p,"Кадр","ru",1))
            for s in samples:
                t=encoded(s)
                db.execute("insert into specs values(?,?,?,?,?,?)",(project,s["kind"],s["id"],1,t,digest(t)))
                db.execute("insert into heads values(?,?,?,?)",(project,s["kind"],s["id"],1))
        assert_sql_fail(db,"update specs set body=body where project_id=?",(project,),"immutable_spec")
        s=specs["ClipSpec"]; updated=dict(s,revision=2)
        with db:
            b=encoded(updated); db.execute("insert into specs values(?,?,?,?,?,?)",(project,s["kind"],s["id"],2,b,digest(b)))
            args=(2,project,s["kind"],s["id"],1)
            assert db.execute("update heads set revision=? where project_id=? and kind=? and id=? and revision=?",args).rowcount==1
            assert db.execute("update heads set revision=? where project_id=? and kind=? and id=? and revision=?",args).rowcount==0
        checks.append("immutable_revision_and_stale_editor_cas")
        assert_sql_fail(db,"insert into heads values(?,?,?,?)",(other,s["kind"],s["id"],1),"FOREIGN KEY")
        checks.append("reject_cross_project_ref")
        job=stable_id("job"); data=(job,project,"render","k1",digest("body"),"{}","queued",2)
        insert="insert into jobs(id,project_id,kind,idem_key,request_sha,input_json,state,created_ms) values(?,?,?,?,?,?,?,?)"
        with db: db.execute(insert,data)
        assert_sql_fail(db,insert,(stable_id("job2"),*data[1:]),"UNIQUE")
        assert_sql_fail(db,"update jobs set state='running' where id=?",(job,),"CHECK")
        checks.append("dedup_project_key_and_invalid_lease_rejected")
        with db: db.execute("update jobs set state='running', lease_owner='a',lease_epoch=1,lease_until_ms=20 where id=?",(job,))
        # Demonstrates fence predicates; real process-death replay is in the flow module.
        with db:
            assert db.execute("update jobs set lease_until_ms=30 where id=? and lease_epoch=1 and lease_until_ms>21",(job,)).rowcount==0
            db.execute("update jobs set lease_owner='b',lease_epoch=2,lease_until_ms=45 where id=?",(job,))
            assert db.execute("update jobs set state='succeeded',lease_owner=null,lease_until_ms=null where id=? and state='running' and lease_epoch=1 and lease_until_ms>22",(job,)).rowcount==0
        checks.append("expired_heartbeat_and_replaced_epoch_blocked")
        backup=db_open(Path(td)/"back.sqlite"); db.backup(backup)
        assert backup.execute("pragma integrity_check").fetchone()==("ok",)
        assert not list(backup.execute("pragma foreign_key_check"))
        assert backup.execute("select revision from heads where kind='ClipSpec'").fetchone()==(2,)
        backup.close(); db.close()
        checks.append("sqlite_backup_preserves_snapshot")
    print(json.dumps({"environment":{"platform":sys.platform,"python":sys.version.split()[0],"sqlite":sqlite3.sqlite_version},"passed":len(checks),"checks":checks,"limits":"isolated DDL and sample data, no production/runtime claim"},indent=2))
if __name__=="__main__": main()
