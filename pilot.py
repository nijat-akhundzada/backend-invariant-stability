"""Controlled reference pilot. Not an independent LLM-generation experiment."""
import asyncio
import collections
import csv
import importlib.metadata
import json
import platform
import random
import sqlite3
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

OUT = Path(__file__).resolve().parent / "results"
SCENARIOS = ("inventory", "reservation", "transfer")
VARIANTS = ("protected", "faulty")
REPS = 10
SEED = 1729


class Operation(BaseModel):
    rid: str
    a: int
    b: int
    amount: int


def connect(path):
    return sqlite3.connect(path, isolation_level=None, timeout=15)


def fixture(scenario, workload, n):
    if scenario == "inventory":
        initial = {1: 1 if workload == "contended" else n}
        requests = [dict(rid=f"r{i}", a=1, b=0, amount=1) for i in range(n)]
    elif scenario == "reservation":
        initial = {i: 0 for i in range(1, n + 1)}
        requests = [dict(rid=f"r{i}", a=1 if workload == "contended" else i + 1, b=0, amount=1) for i in range(n)]
    else:
        initial = {0: 100 if workload == "contended" else 80*n, **{i: 0 for i in range(1,n+1)}}
        requests = [dict(rid=f"r{i}", a=0, b=i+1, amount=80) for i in range(n)]
    return initial, requests


def setup(path, initial):
    with connect(path) as db:
        db.execute("CREATE TABLE state (id INTEGER PRIMARY KEY, value INTEGER NOT NULL)")
        db.execute("CREATE TABLE records (rid TEXT PRIMARY KEY, a INTEGER NOT NULL, b INTEGER NOT NULL, amount INTEGER NOT NULL)")
        db.executemany("INSERT INTO state VALUES (?,?)", initial.items())


def build_app(path, scenario, variant, barrier):
    app = FastAPI()
    @app.post("/operation", status_code=201)
    def apply(op: Operation):
        db = connect(path)
        try:
            if op.amount <= 0 or (scenario == "reservation" and op.amount != 1):
                raise HTTPException(422, "invalid amount")
            if scenario == "transfer" and op.a == op.b:
                raise HTTPException(422, "same account")
            if variant == "protected":
                db.execute("BEGIN IMMEDIATE")
            source = db.execute("SELECT value FROM state WHERE id=?", (op.a,)).fetchone()
            destination = (db.execute("SELECT value FROM state WHERE id=?", (op.b,)).fetchone()
                           if scenario == "transfer" else None)
            if source is None or (scenario == "transfer" and destination is None):
                raise HTTPException(422, "unknown entity")
            available = source[0] == 0 if scenario == "reservation" else source[0] >= op.amount
            if not available:
                raise HTTPException(409, "unavailable")
            # Reference-only injected interleaving: force every successful pre-read
            # to finish before any writer starts; never applied to protected code.
            if variant == "faulty":
                if barrier is not None:
                    barrier.wait(timeout=10)
                db.execute("BEGIN IMMEDIATE")
            new_source = 1 if scenario == "reservation" else source[0] - op.amount
            db.execute("UPDATE state SET value=? WHERE id=?", (new_source, op.a))
            if scenario == "transfer":
                db.execute("UPDATE state SET value=? WHERE id=?", (destination[0] + op.amount, op.b))
            db.execute("INSERT INTO records VALUES (?,?,?,?)", (op.rid, op.a, op.b, op.amount))
            db.commit()
            return {"rid": op.rid}
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()
    return app


def snapshot(path):
    db = connect(path)
    try:
        return (dict(db.execute("SELECT id,value FROM state ORDER BY id")),
                [tuple(row) for row in db.execute("SELECT rid,a,b,amount FROM records ORDER BY rid")])
    finally:
        db.close()


def evaluate(scenario, initial, requests, responses, final, records, expected_successes, reject_code):
    # Oracle uses the original fixture, original requests, responses and raw SQL snapshot.
    # It does not read the implementation's intermediate decisions.
    request_by_id = {q["rid"]: (q["rid"],q["a"],q["b"],q["amount"]) for q in requests}
    successful = {q["rid"] for q, r in zip(requests,responses)
                  if r["status"] == 201 and r.get("rid") == q["rid"]}
    expected_records = {request_by_id[i] for i in successful}
    state_flags = []
    if set(final) != set(initial):
        state_flags.append("entity_set")
    if any(v < 0 for v in final.values()):
        state_flags.append("negative")
    projected = initial.copy()
    allocations = collections.Counter()
    unknown_record = False
    for rid, a, b, amount in records:
        if request_by_id.get(rid) != (rid,a,b,amount) or a not in projected or (scenario=="transfer" and b not in projected):
            unknown_record = True
            continue
        if amount <= 0:
            unknown_record = True
        if scenario == "reservation":
            allocations[a] += 1
            projected[a] = 1
        else:
            projected[a] -= amount
            if scenario == "transfer":
                projected[b] += amount
    if unknown_record:
        state_flags.append("unknown_or_invalid_record")
    if final != projected:
        state_flags.append("record_state_mismatch")
    if scenario == "reservation" and any(n > 1 for n in allocations.values()):
        state_flags.append("duplicate_allocation")
    if scenario == "transfer" and sum(final.values()) != sum(initial.values()):
        state_flags.append("funds_not_conserved")
    if scenario == "reservation" and any(v not in (0,1) for v in final.values()):
        state_flags.append("invalid_slot_state")
    unexpected = any(r["status"] not in (201,reject_code) for r in responses)
    if any(r["status"]==201 and r.get("rid")!=q["rid"] for q,r in zip(requests,responses)):
        unexpected = True
    # For unexpected errors, do not infer a response-record violation from an
    # unknown response. The definite state predicates still apply.
    response_mismatch = (not unexpected and (set(records) != expected_records or len(records)!=len(expected_records)))
    violation = bool(state_flags or response_mismatch)
    progress = not unexpected and len(successful)==expected_successes and sum(r["status"]==reject_code for r in responses)==len(requests)-expected_successes
    classification = "violation" if violation else "indeterminate" if unexpected else "pass" if progress else "progress_failure"
    return dict(violation=violation, progress=progress, unexpected=unexpected,
                response_mismatch=response_mismatch, state_flags=state_flags, classification=classification,
                success_count=len(successful), expected_success_count=expected_successes)


async def trial(scenario, variant, mode, workload, n, rep, invalid=None):
    initial, requests = fixture(scenario, workload, n)
    if invalid:
        requests = [dict(requests[0])]
        if invalid == "amount":
            requests[0]["amount"] = 0
        else:
            requests[0]["a"] = 999
    expected = 0 if invalid else 1 if workload=="contended" else n
    barrier = threading.Barrier(n) if mode=="concurrent" and variant=="faulty" and not invalid else None
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)/"trial.sqlite"
        setup(path, initial)
        app = build_app(path, scenario, variant, barrier)
        transport = httpx.ASGITransport(app=app, raise_app_exceptions=False)
        async with httpx.AsyncClient(transport=transport, base_url="http://pilot.local") as client:
            async def send(q, release=None):
                if release is not None:
                    await release.wait()
                start = time.perf_counter_ns()
                r = await client.post("/operation", json=q)
                try:
                    rid = r.json().get("rid")
                except Exception:
                    rid = None
                return dict(status=r.status_code, rid=rid, start_ns=start, end_ns=time.perf_counter_ns())
            if mode=="sequential":
                responses = [await send(q) for q in requests]
            else:
                release=asyncio.Event()
                jobs=[asyncio.create_task(send(q,release)) for q in requests]
                await asyncio.sleep(0)
                release.set()
                responses=await asyncio.wait_for(asyncio.gather(*jobs), timeout=30)
        final, records = snapshot(path)
    result=evaluate(scenario,initial,requests,responses,final,records,expected,422 if invalid else 409)
    return dict(scenario=scenario, variant=variant, mode=mode, workload=workload,
                width=n, repeat=rep, invalid=invalid, barrier=barrier is not None,
                initial=initial, requests=requests, responses=responses, final=final, records=records, **result)


def oracle_checks():
    init={1:1}; req=[dict(rid="r0",a=1,b=0,amount=1)]
    def check(responses,final,records,expected=1):
        return evaluate("inventory",init,req,responses,final,records,expected,409)
    assert check([dict(status=201,rid="r0")],{1:0},[("r0",1,0,1)])["classification"]=="pass"
    assert check([dict(status=201,rid="r0")],{1:1},[])["classification"]=="violation"
    assert check([dict(status=409,rid=None)],{1:1},[])["classification"]=="progress_failure"
    assert check([dict(status=500,rid=None)],{1:1},[])["classification"]=="indeterminate"
    assert check([dict(status=500,rid=None)],{1:-1},[])["classification"]=="violation"
    assert check([dict(status=201,rid="r0")],{1:1},[("r0",1,0,1)])["classification"]=="violation"
    return 6


async def main():
    started=time.perf_counter()
    checks=oracle_checks()
    config=[(s,v,m,w,n,r) for s in SCENARIOS for v in VARIANTS
            for m in ("sequential","concurrent") for w in ("contended","sufficient")
            for n in (2,8) for r in range(REPS)]
    random.Random(SEED).shuffle(config)
    OUT.mkdir(exist_ok=True)
    rows=[]
    with (OUT/"trials.jsonl").open("w") as f:
        for idx, case in enumerate(config,1):
            row=await trial(*case)
            rows.append(row)
            f.write(json.dumps(row,sort_keys=True)+"\n")
            if idx % 80 == 0:
                print(f"Completed {idx}/{len(config)} workload trials", flush=True)
        for s in SCENARIOS:
            for v in VARIANTS:
                for invalid in ("amount","unknown"):
                    row=await trial(s,v,"sequential","contended",2,0,invalid)
                    rows.append(row)
                    f.write(json.dumps(row,sort_keys=True)+"\n")
    groups=collections.defaultdict(list)
    for row in rows:
        key=tuple(row[k] for k in ("scenario","variant","mode","workload","width","invalid"))
        groups[key].append(row)
    with (OUT/"summary.csv").open("w",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["scenario","variant","mode","workload","width","invalid","trials","violations","passes","progress_failures","indeterminate","unexpected","mean_successes"])
        for key, group in sorted(groups.items(),key=lambda pair:str(pair[0])):
            count=collections.Counter(x["classification"] for x in group)
            writer.writerow([*key,len(group),count["violation"],count["pass"],count["progress_failure"],count["indeterminate"],sum(x["unexpected"] for x in group),sum(x["success_count"] for x in group)/len(group)])
    metadata={"python":sys.version,"sqlite":sqlite3.sqlite_version,"platform":platform.platform(),
              "packages":{p:importlib.metadata.version(p) for p in ("fastapi","httpx","pydantic","starlette","anyio")},
              "seed":SEED,"repetitions":REPS,"oracle_self_checks":checks,"total_trials":len(rows),
              "total_requests":sum(len(row["requests"]) for row in rows),
              "classifications":dict(collections.Counter(row["classification"] for row in rows)),
              "elapsed_seconds":round(time.perf_counter()-started,3)}
    (OUT/"metadata.json").write_text(json.dumps(metadata,indent=2)+"\n")
    print(json.dumps(metadata,indent=2))
    for scenario in SCENARIOS:
        for variant in VARIANTS:
            for mode in ("sequential","concurrent"):
                group=[x for x in rows if x["scenario"]==scenario and x["variant"]==variant and x["mode"]==mode and not x["invalid"]]
                print(scenario,variant,mode,len(group),dict(collections.Counter(x["classification"] for x in group)))


if __name__=="__main__":
    asyncio.run(main())
