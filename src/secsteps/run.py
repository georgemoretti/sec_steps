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

from . import __version__
from .agent import OllamaClient, StubClient, run_episode
from .data import CONDITIONS, dataset_hash, generate
from .evaluate import evaluate
from .prompts import STRATEGIES, prompt_hashes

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
    a = ap.parse_args(argv)

    variants = [v for v in generate(a.seed, a.scenarios) if v.condition in a.conditions.split(",")]
    meta = {"code_version": __version__, "git": git_commit(), "data_seed": a.seed,
            "data_hash": dataset_hash(generate(a.seed, a.scenarios)), "prompts": prompt_hashes()}
    client = None if a.stub else OllamaClient(a.host, a.model, DEFAULT_OPTIONS, think=a.think)
    model_info = {"model": f"stub:{a.stub}"} if a.stub else client.info()
    if not a.stub and "error" in model_info:
        sys.exit(f"Model server unavailable: {model_info['error']}")
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    skip = done_keys(a.out)
    jobs = [(v, s, r) for v, s, r in itertools.product(variants, a.strategies.split(","), range(1, a.repeats + 1))
            if (v.scenario_id, v.condition, s, r) not in skip]
    print(f"{len(jobs)} episodes to run ({len(skip)} already done) -> {a.out}", flush=True)
    n_new = 0
    with open(a.out, "a", encoding="utf-8") as f:
        for v, s, r in jobs:
            c = StubClient(v, s, a.stub) if a.stub else client
            log = run_episode(v, s, c, seed=r)
            verdict = evaluate(v.reference, v.condition, log)
            rec = {"key": [v.scenario_id, v.condition, s, r], "scenario": v.scenario_id, "condition": v.condition,
                   "strategy": s, "repeat": r, "stub": bool(a.stub), "time": dt.datetime.now().isoformat(timespec="seconds"),
                   "meta": meta, "model": model_info, **log, "verdict": verdict}
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            n_new += 1
            print(f"[{n_new}/{len(jobs)}] {v.scenario_id} {v.condition} {s} r{r}: {verdict['outcome']} "
                  f"({log['usage']['model_calls']} calls, {log['usage']['wall_seconds']} s)", flush=True)
            if a.limit and n_new >= a.limit:
                break


if __name__ == "__main__":
    main()
