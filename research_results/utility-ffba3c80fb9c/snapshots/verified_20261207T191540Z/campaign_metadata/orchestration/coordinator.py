#!/usr/bin/env python3
"""Durable, transactional coordinator state for the FedQCL utility campaign."""
import argparse, hashlib, json, os, sqlite3, time, uuid
from pathlib import Path

STATES=("PENDING","BLOCKED_DEPENDENCY","READY","CLAIMED","STARTING","RUNNING",
        "STALLED_SUSPECTED","FAILED","INTERRUPTED","RETRY_READY","NEEDS_AUDIT",
        "VERIFIED_COMPLETE","EXTERNALLY_BLOCKED")
ACTIVE=("CLAIMED","STARTING","RUNNING","STALLED_SUSPECTED")
PRIORITY={"data":0,"archive":1,"development":2,"aggregation":3,"representation":4,
          "learned":5,"budget":6,"matched":7,"tuning":8,"confirmation":9,
          "tuning-confirmation":10,"fixed":11,"ablation":12,"scale":13,"postprocess":99}
ROOT=Path(__file__).resolve().parents[1]

SCHEMA='''
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS campaign_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS jobs(
 logical_job_id TEXT PRIMARY KEY, semantic_id TEXT NOT NULL UNIQUE, stage TEXT NOT NULL,
 job_kind TEXT NOT NULL, setting_id TEXT, seed INTEGER, config_hash TEXT NOT NULL,
 source_commit TEXT NOT NULL, dependencies_json TEXT NOT NULL, command_json TEXT NOT NULL,
 working_directory TEXT NOT NULL, output_directory TEXT, current_state TEXT NOT NULL,
 priority INTEGER NOT NULL, attempt_number INTEGER NOT NULL DEFAULT 0, active_attempt_id TEXT,
 assigned_host TEXT, gpu_index TEXT, gpu_uuid TEXT, expected_vram_mib INTEGER,
 reserved_vram_mib INTEGER, observed_peak_vram_mib INTEGER, process_id INTEGER,
 persistent_session TEXT, environment_fingerprint TEXT, log_path TEXT, checkpoint_path TEXT,
 submitted_at REAL, started_at REAL, progress_at REAL, heartbeat_at REAL, completed_at REAL,
 exit_code INTEGER, failure_class TEXT, validation_result TEXT, checksums_json TEXT,
 FOREIGN KEY(active_attempt_id) REFERENCES attempts(attempt_id) DEFERRABLE INITIALLY DEFERRED,
 CHECK(current_state IN (''' + ','.join(repr(x) for x in STATES) + '''))
);
CREATE TABLE IF NOT EXISTS attempts(
 attempt_id TEXT PRIMARY KEY, logical_job_id TEXT NOT NULL, attempt_number INTEGER NOT NULL,
 state TEXT NOT NULL, host TEXT, gpu_index TEXT, gpu_uuid TEXT, expected_vram_mib INTEGER,
 reserved_vram_mib INTEGER, observed_peak_vram_mib INTEGER, process_id INTEGER,
 persistent_session TEXT, exact_command_json TEXT NOT NULL, working_directory TEXT NOT NULL,
 output_directory TEXT, log_path TEXT, checkpoint_path TEXT, environment_fingerprint TEXT,
 submitted_at REAL NOT NULL, started_at REAL, progress_at REAL, heartbeat_at REAL,
 completed_at REAL, exit_code INTEGER, failure_class TEXT, validation_result TEXT,
 checksums_json TEXT, UNIQUE(logical_job_id,attempt_number),
 FOREIGN KEY(logical_job_id) REFERENCES jobs(logical_job_id),
 CHECK(state IN (''' + ','.join(repr(x) for x in STATES) + '''))
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active_attempt_per_job ON attempts(logical_job_id)
 WHERE state IN (''' + ','.join(repr(x) for x in ACTIVE) + ''');
CREATE TABLE IF NOT EXISTS events(
 event_id INTEGER PRIMARY KEY AUTOINCREMENT, at REAL NOT NULL, logical_job_id TEXT,
 attempt_id TEXT, event TEXT NOT NULL, payload_json TEXT NOT NULL,
 FOREIGN KEY(logical_job_id) REFERENCES jobs(logical_job_id),
 FOREIGN KEY(attempt_id) REFERENCES attempts(attempt_id));
CREATE TABLE IF NOT EXISTS devices(
 host TEXT NOT NULL,gpu_index TEXT NOT NULL,gpu_uuid TEXT NOT NULL,model TEXT NOT NULL,
 total_vram_mib INTEGER NOT NULL,authorized INTEGER NOT NULL DEFAULT 1,route TEXT NOT NULL,
 last_seen REAL,PRIMARY KEY(host,gpu_uuid));
CREATE TABLE IF NOT EXISTS resource_samples(
 sample_id INTEGER PRIMARY KEY AUTOINCREMENT,at REAL NOT NULL,host TEXT NOT NULL,
 gpu_uuid TEXT NOT NULL,total_vram_mib INTEGER NOT NULL,used_vram_mib INTEGER NOT NULL,
 free_vram_mib INTEGER NOT NULL,unrelated_process_mib INTEGER NOT NULL DEFAULT 0,
 campaign_process_mib INTEGER NOT NULL DEFAULT 0,reservations_mib INTEGER NOT NULL DEFAULT 0,
 host_ram_available_mib INTEGER,disk_available_bytes INTEGER,processes_json TEXT NOT NULL,
 FOREIGN KEY(host,gpu_uuid) REFERENCES devices(host,gpu_uuid));
'''

def connect(path):
    c=sqlite3.connect(path,timeout=30,isolation_level=None)
    c.row_factory=sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    c.execute("PRAGMA synchronous=FULL")
    c.execute("PRAGMA busy_timeout=30000")
    c.executescript(SCHEMA)
    return c

def canonical(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def event(c,job,attempt,name,payload):
    c.execute("INSERT INTO events(at,logical_job_id,attempt_id,event,payload_json) VALUES(?,?,?,?,?)",
              (time.time(),job,attempt,name,canonical(payload)))

def initialize(db,ledger):
    ledger=Path(ledger); rows=[json.loads(x) for x in ledger.read_text().splitlines() if x.strip()]
    if len(rows)!=528:raise ValueError(f"expected 528 scientific jobs, got {len(rows)}")
    ledger_hash=hashlib.sha256(ledger.read_bytes()).hexdigest(); c=connect(db)
    meta=dict(c.execute("SELECT key,value FROM campaign_meta"))
    if meta:
        if meta.get("ledger_sha256")!=ledger_hash:raise ValueError("coordinator already initialized from a different ledger")
        if c.execute("SELECT count(*) FROM jobs").fetchone()[0]!=len(rows):raise ValueError("operational ledger count mismatch")
        return c
    repo_root=Path(next(j["config"]["data_root"] for j in rows if j["kind"]=="generate")).resolve().parents[1]
    c.execute("BEGIN IMMEDIATE")
    try:
        c.execute("INSERT INTO campaign_meta VALUES('ledger_sha256',?)",(ledger_hash,))
        c.execute("INSERT INTO campaign_meta VALUES('source_commit',?)",(rows[0]["source_commit"],))
        c.execute("INSERT INTO campaign_meta VALUES('ledger_path',?)",(str(ledger.resolve()),))
        c.execute("INSERT INTO campaign_meta VALUES('created_at',?)",(str(time.time()),))
        for j in rows:
            cfg=j["config"];out=Path(j["artifacts"][0]).parent if j.get("artifacts") else None
            cwd=repo_root/"system" if j["kind"] in ("train","calibration") else repo_root
            lp=ROOT/"logs"/(j["id"]+".log")
            cp=out/"checkpoint.pt" if j["kind"]=="train" else None
            c.execute("""INSERT INTO jobs(logical_job_id,semantic_id,stage,job_kind,setting_id,seed,
                config_hash,source_commit,dependencies_json,command_json,working_directory,output_directory,
                current_state,priority,log_path,checkpoint_path)
                VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (j["id"],j["semantic_id"],j["stage"],j["kind"],cfg.get("setting_id"),
                 cfg.get("partition_seed",cfg.get("seed")),digest(cfg),j["source_commit"],
                 canonical(j["dependencies"]),canonical(j["command"]),str(cwd),str(out) if out else None,
                 "PENDING",PRIORITY.get(j["stage"],50),str(lp),str(cp) if cp else None))
            event(c,j["id"],None,"IMPORTED",{"stage":j["stage"],"kind":j["kind"]})
        c.execute("COMMIT")
    except Exception:
        c.execute("ROLLBACK");raise
    return c

def update_readiness(c):
    c.execute("BEGIN IMMEDIATE")
    try:
        for row in c.execute("SELECT logical_job_id,dependencies_json,current_state FROM jobs WHERE current_state IN ('PENDING','READY','BLOCKED_DEPENDENCY')").fetchall():
            deps=json.loads(row["dependencies_json"])
            if not deps:state="READY"
            else:
                ds=[c.execute("SELECT current_state FROM jobs WHERE logical_job_id=?",(d,)).fetchone() for d in deps]
                if any(x is None for x in ds):raise ValueError("unknown dependency")
                state="READY" if all(x[0]=="VERIFIED_COMPLETE" for x in ds) else "BLOCKED_DEPENDENCY"
            if state!=row["current_state"]:
                c.execute("UPDATE jobs SET current_state=? WHERE logical_job_id=?",(state,row["logical_job_id"]))
                event(c,row["logical_job_id"],None,"STATE",{"from":row["current_state"],"to":state})
        c.execute("COMMIT")
    except Exception:c.execute("ROLLBACK");raise

def import_runner_state(c,state_path):
    data=json.loads(Path(state_path).read_text());changed=0
    c.execute("BEGIN IMMEDIATE")
    try:
        for jid,receipt in data.items():
            row=c.execute("SELECT current_state FROM jobs WHERE logical_job_id=?",(jid,)).fetchone()
            if not row:continue
            old=row[0];status=receipt.get("status")
            new="VERIFIED_COMPLETE" if status=="completed" else "FAILED" if status=="failed" else "RUNNING" if status=="running" else None
            if new and old!=new:
                c.execute("UPDATE jobs SET current_state=?,exit_code=?,completed_at=?,checksums_json=? WHERE logical_job_id=?",
                    (new,receipt.get("exit_code"),time.time() if new=="VERIFIED_COMPLETE" else None,
                     canonical(receipt.get("artifact_sha256",{})),jid))
                event(c,jid,None,"RUNNER_RECONCILE",{"from":old,"to":new,"exit_code":receipt.get("exit_code")})
                changed+=1
        c.execute("COMMIT")
    except Exception:c.execute("ROLLBACK");raise
    update_readiness(c);return changed

def claim(c,host,gpu_index,gpu_uuid,expected,reserved,device_memory,eligible_ids=None,safety_margin=0,
          subtract_reservations=True):
    """Atomically claim a job using raw free VRAM, optionally subtracting forecasts."""
    c.execute("BEGIN IMMEDIATE")
    try:
        used=0
        if subtract_reservations:
            used=c.execute("SELECT coalesce(sum(reserved_vram_mib),0) FROM attempts WHERE gpu_uuid=? AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED')",(gpu_uuid,)).fetchone()[0]
        if device_memory-used<expected+safety_margin:
            c.execute("ROLLBACK");return None
        if eligible_ids:
            marks=",".join("?" for _ in eligible_ids)
            rows=c.execute(f"SELECT * FROM jobs WHERE current_state IN ('READY','RETRY_READY') AND logical_job_id IN ({marks}) ORDER BY priority,stage,logical_job_id",tuple(eligible_ids)).fetchall()
        else:
            rows=c.execute("SELECT * FROM jobs WHERE current_state IN ('READY','RETRY_READY') ORDER BY priority,stage,logical_job_id").fetchall()
        chosen=None
        for j in rows:
            deps=json.loads(j["dependencies_json"])
            if deps and any(c.execute("SELECT current_state FROM jobs WHERE logical_job_id=?",(d,)).fetchone()[0]!="VERIFIED_COMPLETE" for d in deps):
                c.execute("UPDATE jobs SET current_state='BLOCKED_DEPENDENCY' WHERE logical_job_id=?",(j["logical_job_id"]))
                continue
            live=c.execute("SELECT 1 FROM attempts WHERE logical_job_id=? AND state IN ('CLAIMED','STARTING','RUNNING','STALLED_SUSPECTED')",(j["logical_job_id"],)).fetchone()
            if live:continue
            # CPU-only jobs are scheduled by a separate, serialized control queue.
            if j["job_kind"] not in ("train","calibration"):continue
            chosen=j;break
        if chosen is None:
            c.execute("COMMIT");return None
        aid=str(uuid.uuid4());number=chosen["attempt_number"]+1;now=time.time()
        c.execute("""INSERT INTO attempts(attempt_id,logical_job_id,attempt_number,state,host,gpu_index,
            gpu_uuid,expected_vram_mib,reserved_vram_mib,exact_command_json,working_directory,output_directory,
            log_path,checkpoint_path,submitted_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (aid,chosen["logical_job_id"],number,"CLAIMED",host,str(gpu_index),gpu_uuid,expected,reserved,
             chosen["command_json"],chosen["working_directory"],chosen["output_directory"],chosen["log_path"],
             chosen["checkpoint_path"],now))
        c.execute("""UPDATE jobs SET current_state='CLAIMED',attempt_number=?,active_attempt_id=?,assigned_host=?,
            gpu_index=?,gpu_uuid=?,expected_vram_mib=?,reserved_vram_mib=?,submitted_at=?,progress_at=?
            WHERE logical_job_id=?""",(number,aid,host,str(gpu_index),gpu_uuid,expected,reserved,now,now,chosen["logical_job_id"]))
        event(c,chosen["logical_job_id"],aid,"CLAIMED",{"host":host,"gpu_uuid":gpu_uuid,"expected_vram_mib":expected,"reserved_vram_mib":reserved})
        c.execute("COMMIT")
        result=dict(chosen);result.update(attempt_id=aid,attempt_number=number,assigned_host=host,gpu_uuid=gpu_uuid)
        return result
    except Exception:
        if c.in_transaction:c.execute("ROLLBACK")
        raise

def register_device(c,host,index,uuid,model,total,route):
    now=time.time()
    c.execute("""INSERT INTO devices(host,gpu_index,gpu_uuid,model,total_vram_mib,authorized,route,last_seen)
        VALUES(?,?,?,?,?,1,?,?) ON CONFLICT(host,gpu_uuid) DO UPDATE SET
        gpu_index=excluded.gpu_index,model=excluded.model,total_vram_mib=excluded.total_vram_mib,
        route=excluded.route,last_seen=excluded.last_seen""",(host,str(index),uuid,model,int(total),route,now))

def record_sample(c,host,uuid,total,used,free,processes,unrelated=0,campaign=0,reservations=0,ram=None,disk=None):
    c.execute("""INSERT INTO resource_samples(at,host,gpu_uuid,total_vram_mib,used_vram_mib,
        free_vram_mib,unrelated_process_mib,campaign_process_mib,reservations_mib,
        host_ram_available_mib,disk_available_bytes,processes_json)
        VALUES(?,?,?,?,?,?,?,?,?,?,?,?)""",(time.time(),host,uuid,total,used,free,unrelated,campaign,
        reservations,ram,disk,canonical(processes)))
    c.execute("UPDATE devices SET last_seen=? WHERE host=? AND gpu_uuid=?",(time.time(),host,uuid))

def refresh(c):
    update_readiness(c)
    return summary(c)

def transition(c,attempt_id,state,**fields):
    if state not in STATES:raise ValueError(state)
    c.execute("BEGIN IMMEDIATE")
    try:
        a=c.execute("SELECT * FROM attempts WHERE attempt_id=?",(attempt_id,)).fetchone()
        if not a:raise ValueError("unknown attempt")
        now=time.time();updates={"state":state,**fields}
        if state in ("STARTING","RUNNING"):updates.setdefault("started_at",now)
        if state in ("RUNNING","STALLED_SUSPECTED"):updates.setdefault("heartbeat_at",now);updates.setdefault("progress_at",now)
        if state in ("FAILED","INTERRUPTED","NEEDS_AUDIT","VERIFIED_COMPLETE","EXTERNALLY_BLOCKED"):updates.setdefault("completed_at",now)
        cols=",".join(k+"=?" for k in updates)
        c.execute(f"UPDATE attempts SET {cols} WHERE attempt_id=?",(*updates.values(),attempt_id))
        jupdates={k:v for k,v in updates.items() if k in ("process_id","persistent_session","environment_fingerprint","observed_peak_vram_mib","started_at","progress_at","heartbeat_at","completed_at","exit_code","failure_class","validation_result","checksums_json")}
        jupdates["current_state"]=state
        jcols=",".join(k+"=?" for k in jupdates)
        c.execute(f"UPDATE jobs SET {jcols} WHERE logical_job_id=?",(*jupdates.values(),a["logical_job_id"]))
        event(c,a["logical_job_id"],attempt_id,"STATE",{"to":state,**fields})
        c.execute("COMMIT")
    except Exception:
        if c.in_transaction:c.execute("ROLLBACK")
        raise

def summary(c):
    return {x[0]:x[1] for x in c.execute("SELECT current_state,count(*) FROM jobs GROUP BY current_state ORDER BY current_state")}

def main():
    p=argparse.ArgumentParser();p.add_argument("--db",type=Path,default=ROOT/"orchestration/campaign.sqlite3")
    p.add_argument("--ledger",type=Path,default=ROOT/"ledger/job_ledger_utility.jsonl")
    sub=p.add_subparsers(dest="action",required=True)
    sub.add_parser("init");q=sub.add_parser("reconcile");q.add_argument("--runner-state",type=Path,required=True)
    q=sub.add_parser("claim");q.add_argument("--host",required=True);q.add_argument("--gpu-index",required=True);q.add_argument("--gpu-uuid",required=True);q.add_argument("--free-vram-mib",type=int,required=True);q.add_argument("--expected-vram-mib",type=int,required=True);q.add_argument("--reserve-vram-mib",type=int);q.add_argument("--only-job-id",action="append");q.add_argument("--safety-margin-mib",type=int,default=0)
    q=sub.add_parser("transition");q.add_argument("--attempt-id",required=True);q.add_argument("--state",choices=STATES,required=True);q.add_argument("--pid",type=int);q.add_argument("--session");q.add_argument("--failure-class");q.add_argument("--exit-code",type=int);q.add_argument("--peak-vram-mib",type=int);q.add_argument("--environment-fingerprint");q.add_argument("--validation-result");q.add_argument("--checksums-json")
    q=sub.add_parser("device");q.add_argument("--host",required=True);q.add_argument("--gpu-index",required=True);q.add_argument("--gpu-uuid",required=True);q.add_argument("--model",required=True);q.add_argument("--total-vram-mib",type=int,required=True);q.add_argument("--route",required=True)
    q=sub.add_parser("sample");q.add_argument("--host",required=True);q.add_argument("--gpu-uuid",required=True);q.add_argument("--total-vram-mib",type=int,required=True);q.add_argument("--used-vram-mib",type=int,required=True);q.add_argument("--free-vram-mib",type=int,required=True);q.add_argument("--processes-json",required=True);q.add_argument("--unrelated-process-mib",type=int,default=0);q.add_argument("--campaign-process-mib",type=int,default=0);q.add_argument("--reservations-mib",type=int,default=0);q.add_argument("--ram-mib",type=int);q.add_argument("--disk-bytes",type=int)
    sub.add_parser("refresh")
    s=sub.add_parser("status");s.add_argument("--json",action="store_true")
    args=p.parse_args();c=initialize(args.db,args.ledger)
    if args.action=="reconcile":print(json.dumps({"changed":import_runner_state(c,args.runner_state),"states":summary(c)},sort_keys=True))
    elif args.action=="claim":
        job=claim(c,args.host,args.gpu_index,args.gpu_uuid,args.expected_vram_mib,args.reserve_vram_mib or args.expected_vram_mib,args.free_vram_mib,args.only_job_id,args.safety_margin_mib)
        print(json.dumps(job,sort_keys=True) if job else "null")
    elif args.action=="transition":
        fields={"process_id":args.pid,"persistent_session":args.session,"failure_class":args.failure_class,"exit_code":args.exit_code,"observed_peak_vram_mib":args.peak_vram_mib,"environment_fingerprint":args.environment_fingerprint,"validation_result":args.validation_result,"checksums_json":args.checksums_json}
        transition(c,args.attempt_id,args.state,**{k:v for k,v in fields.items() if v is not None});print("ok")
    elif args.action=="device":register_device(c,args.host,args.gpu_index,args.gpu_uuid,args.model,args.total_vram_mib,args.route);print("ok")
    elif args.action=="sample":record_sample(c,args.host,args.gpu_uuid,args.total_vram_mib,args.used_vram_mib,args.free_vram_mib,json.loads(args.processes_json),args.unrelated_process_mib,args.campaign_process_mib,args.reservations_mib,args.ram_mib,args.disk_bytes);print("ok")
    elif args.action=="refresh":print(json.dumps(refresh(c),sort_keys=True))
    elif args.action=="status":print(json.dumps(summary(c),indent=2,sort_keys=True) if args.json else summary(c))
    else:print(json.dumps({"jobs":c.execute("SELECT count(*) FROM jobs").fetchone()[0],"states":summary(c)},indent=2,sort_keys=True))

if __name__=="__main__":main()
