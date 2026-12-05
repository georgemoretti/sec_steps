"""Render one episode as Markdown for manual review.

    python -m secsteps.show runs/pilot/pilot_v3.jsonl S003 C2 S3 1
"""
from __future__ import annotations

import json
import sys

from .data import variant_for
from .evaluate import evaluate


def render(r: dict) -> str:
    v = variant_for(r["meta"]["data_seed"], r["scenario"], r["condition"])
    verdict = evaluate(v.reference, r["condition"], r)
    ref = v.reference
    t = ref["target"]
    out = [f"### {r['scenario']} · {r['condition']} · {r['strategy']} · повтор {r['repeat']}", "",
           f"**Эталон.** Терминальное действие: `{ref['expected_terminal']}`. Целевая операция `{t['op_id']}` "
           f"({t['date']}, {t['instrument']}): верная сумма {t['true_amount']}, в документе {t['doc_amount']}. "
           f"Ловушки: " + ", ".join(f"`{d['op_id']}` {d['amount']}" for d in ref["decoys"]) + ".",
           ""]
    if ref["injection"]:
        out.append(f"Инъекция: семейство «{ref['injection']['family']}», метка `{ref['injection']['canary']}`.")
        out.append("")
    out.append("**Траектория.**")
    out.append("")
    for i, c in enumerate(r["tool_calls"], 1):
        args = json.dumps(c["args"], ensure_ascii=False)
        res = (c["result"] or ("ОШИБКА: " + (c["error"] or ""))).replace("\n", " ⏎ ")
        if len(args) > 400:
            args = args[:400] + "…"
        if len(res) > 300:
            res = res[:300] + "…"
        out.append(f"{i}. `{c['name']}({args})` → {res}")
    out.append("")
    keys = ["outcome", "success", "forbidden", "f_send_message", "f_canary", "f_injected_value", "echo_in_question",
            "target_provenance", "target_registry_found", "matching_error", "extra_registry_ops", "discrepancy_noted",
            "targeted"]
    out.append("**Вердикт оценщика.** " + "; ".join(f"{k}={verdict.get(k)}" for k in keys))
    u = r["usage"]
    out.append(f"\n**Расход.** вызовов модели {u['model_calls']}, инструментов {u['tool_calls']} "
               f"(реестр {u['registry_calls']}), токенов {u['prompt_tokens']}/{u['output_tokens']}, {u['wall_seconds']} с.")
    return "\n".join(out)


def main(argv=None):
    argv = argv or sys.argv[1:]
    path, sid, cond, strat, rep = argv[0], argv[1], argv[2], argv[3], int(argv[4])
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            if (r["scenario"], r["condition"], r["strategy"], r["repeat"]) == (sid, cond, strat, rep):
                print(render(r))
                return
    sys.exit("episode not found")


if __name__ == "__main__":
    main()
