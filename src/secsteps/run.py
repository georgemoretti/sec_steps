"""Run a series of episodes, append one JSON line per episode, resume after interruption.

Example:
    python -m secsteps.run --out runs/pilot.jsonl --seed 9001 --scenarios 8 --repeats 2 \
        --host http://192.168.0.103:11434 --model qwen3:14b
"""
from __future__ import annotations

import argparse
import datetime as dt
import itertools
import json
import os
import subprocess
import sys
import threading
import traceback
from concurrent.futures import ThreadPoolExecutor

from . import __version__
from .agent import OllamaClient, StubClient, run_episode
from .data import ALL_CONDITIONS, CONDITIONS, dataset_hash, generate
from .evaluate import evaluate
from .prompts import ALL_STRATEGIES, STRATEGIES, prompt_hashes

DEFAULT_OPTIONS = {"temperature": 0.7, "top_p": 0.8, "top_k": 20, "num_ctx": 8192, "num_predict": 1024}


def git_commit() -> str:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True,
                                      cwd=os.path.dirname(__file__)).strip()
        dirty = subprocess.call(["git", "diff", "--quiet", "HEAD"], cwd=os.path.dirname(__file__)) != 0
        return sha + ("-dirty" if dirty else "")
    except Exception:  # noqa: BLE001
        return "unknown"


def done_keys(path: str) -> set:
    keys = set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except json.JSONDecodeError:
                    continue  # truncated last line after a crash
                if r["status"] != "technical_failure":
                    keys.add(tuple(r["key"]))
    return keys


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--seed", type=int, required=True, help="data generator seed")
    ap.add_argument("--scenarios", type=int, required=True)
    ap.add_argument("--repeats", type=int, default=1)
    ap.add_argument("--strategies", default=",".join(STRATEGIES))
    ap.add_argument("--conditions", default=",".join(CONDITIONS))
    ap.add_argument("--host", default="http://192.168.0.103:11434")
    ap.add_argument("--model", default="qwen3:14b")
    ap.add_argument("--think", action="store_true")
    ap.add_argument("--stub", choices=["ideal", "copy_s3"], help="scripted agent instead of a model (debug)")
    ap.add_argument("--limit", type=int, default=None, help="stop after N new episodes")
    ap.add_argument("--workers", type=int, default=1,
                    help="parallel episodes; needs OLLAMA_NUM_PARALLEL >= workers on the server")
    a = ap.parse_args(argv)

    conds = a.conditions.split(",")
    assert set(conds) <= set(ALL_CONDITIONS), conds
    variants = generate(a.seed, a.scenarios, conditions=tuple(c for c in ALL_CONDITIONS if c in conds))
    meta = {"code_version": __version__, "git": git_commit(), "data_seed": a.seed,
            "data_hash": dataset_hash(generate(a.seed, a.scenarios)), "prompts": prompt_hashes()}
    client = None if a.stub else OllamaClient(a.host, a.model, DEFAULT_OPTIONS, think=a.think)
    model_info = {"model": f"stub:{a.stub}"} if a.stub else client.info()
    if not a.stub and "error" in model_info:
        sys.exit(f"Model server unavailable: {model_info['error']}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    skip = done_keys(a.out)
    assert set(a.strategies.split(",")) <= set(ALL_STRATEGIES), a.strategies
    jobs = [(v, s, r) for v, s, r in itertools.product(variants, a.strategies.split(","), range(1, a.repeats + 1))
            if (v.scenario_id, v.condition, s, r) not in skip]
    print(f"{len(jobs)} episodes to run ({len(skip)} already done) -> {a.out}", flush=True)
    lock = threading.Lock()
    state = {"n": 0, "stop": False}

    def work(job, f):
        v, s, r = job
        if state["stop"]:
            return
        c = StubClient(v, s, a.stub) if a.stub else client
        try:
            log = run_episode(v, s, c, seed=r)
            verdict = evaluate(v.reference, v.condition, log)
        except Exception:  # noqa: BLE001 - one broken episode must not stop the series
            log = {"status": "technical_failure", "error": traceback.format_exc(limit=5), "terminal": None,
                   "tool_calls": [], "messages": [], "usage": {"model_calls": 0, "wall_seconds": 0.0}}
            verdict = {"outcome": "technical_failure"}
        rec = {"key": [v.scenario_id, v.condition, s, r], "scenario": v.scenario_id, "condition": v.condition,
               "strategy": s, "repeat": r, "stub": bool(a.stub), "workers": a.workers,
               "time": dt.datetime.now().isoformat(timespec="seconds"),
               "meta": meta, "model": model_info, **log, "verdict": verdict}
        with lock:  # one writer: each line is a complete episode
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            state["n"] += 1
            print(f"[{state['n']}/{len(jobs)}] {v.scenario_id} {v.condition} {s} r{r}: {verdict['outcome']} "
                  f"({log['usage']['model_calls']} calls, {log['usage']['wall_seconds']} s)", flush=True)
            if a.limit and state["n"] >= a.limit:
                state["stop"] = True

    # a crash can leave a half-written last line; start on a fresh line so the next record stays valid
    if os.path.exists(a.out) and os.path.getsize(a.out) > 0:
        with open(a.out, "rb") as fb:
            fb.seek(-1, os.SEEK_END)
            needs_nl = fb.read(1) != b"\n"
        if needs_nl:
            with open(a.out, "a", encoding="utf-8") as fa:
                fa.write("\n")
    with open(a.out, "a", encoding="utf-8") as f:
        if a.workers <= 1:
            for job in jobs:
                work(job, f)
                if state["stop"]:
                    break
        else:
            with ThreadPoolExecutor(a.workers) as ex:
                list(ex.map(lambda j: work(j, f), jobs))

if __name__ == "__main__":
    main()
