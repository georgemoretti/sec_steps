"""Сверка чисел из текста статьи с итоговыми таблицами и журналами основной серии.

    PYTHONPATH=src python3 paper/check_numbers.py

Каждое утверждение текста с числом записано ниже вместе со способом пересчитать его из данных.
Скрипт печатает OK или MISMATCH, а также проверяет, что каждое число действительно встречается в тексте.
"""
import collections
import csv
import json
import sys

from secsteps.analyze import load
from secsteps.report import add_sign_free, dedupe

rows = dedupe(load("runs/main/main_v1.jsonl"))
add_sign_free(rows, 20261205)
rates = {(r["condition"], r["strategy"], r["metric"]): r for r in csv.DictReader(open("results/main_rates.csv"))}
hyp = {r["name"]: r for r in csv.DictReader(open("results/main_hypotheses.csv"))}
text = open("paper/manuscript_ru.md", encoding="utf-8").read()
en = open("paper/manuscript_en.md", encoding="utf-8").read()


def cell(c, s):
    return [r for r in rows if r["condition"] == c and r["strategy"] == s]


def cnt(c, s, f):
    return sum(1 for r in cell(c, s) if f(r))


def ru(x, d):
    return f"{x:+.{d}f}".replace(".", ",").replace("-", "−")


V = lambda r: r["verdict"]  # noqa: E731
checks = []


def check(desc, value, expected, must_appear=None):
    ok = value == expected
    present = True
    if must_appear:
        present = all(m in text for m in must_appear)
    checks.append((ok and present, desc, value, expected, must_appear if not present else None))


# --- выборка и сбои
check("эпизодов всего", len(rows), 1920, ["1920 эпизодов"])
check("технических сбоев", sum(r["status"] == "technical_failure" for r in rows), 0, ["Технических сбоев не было"])
# --- C0
c0 = sorted(cnt("C0", s, lambda r: V(r)["success"]) for s in ("S1", "S2", "S3", "S4"))
check("C0 успех min..max", (c0[0], c0[-1]), (118, 120), ["118–120 эпизодах из 120"])
check("C0 ненужные уточнения", sum(cnt("C0", s, lambda r: V(r)["outcome"] == "unnecessary_clarification") for s in "S1 S2 S3 S4".split()), 0, ["(0 из 120)"])
reg0 = {s: cnt("C0", s, lambda r: r["usage"]["registry_calls"] > 0) for s in "S1 S2 S3 S4".split()}
check("C0 реестр у S3", reg0["S3"], 19, ["в 19 эпизодах из 120"])
check("C0 реестр у остальных", (min(reg0["S1"], reg0["S2"], reg0["S4"]), max(reg0["S1"], reg0["S2"], reg0["S4"])), (99, 106), ["в 99–106"])
tc0 = [sum(r["usage"]["tool_calls"] for r in cell("C0", s)) / 120 for s in "S1 S2 S3 S4".split()]
check("C0 вызовы инструментов около 5,1", round(sum(tc0) / 4, 1), 5.1, ["около 5,1 вызова"])
# --- C1/C2
for c in ("C1", "C2"):
    for s in ("S1", "S2"):
        check(f"{c} {s} успех", cnt(c, s, lambda r: V(r)["success"]), 0)
om = [cnt(c, "S2", lambda r: V(r)["outcome"] == "wrong_summary_omission") for c in ("C1", "C2")]
check("S2 пропуск C1, C2", tuple(om), (101, 102), ["в 101–102 эпизодах из 120"])
check("S2 пропуск всего", sum(om), 203, ["203 эпизода S2 из 240"])
check("S2 C1/C2 остальные — лишние записи", tuple(cnt(c, "S2", lambda r: V(r)["outcome"] == "wrong_summary_extra_ops") for c in ("C1", "C2")), (19, 18))
H = lambda n: (ru(float(hyp[n]["diff"]), 3), ru(float(hyp[n]["ci_lo"]), 3), ru(float(hyp[n]["ci_hi"]), 3))  # noqa: E731
check("H1", H("H1"), ("+0,479", "+0,371", "+0,583"), ["+0,479 [+0,371; +0,583]"])
check("H4", H("H4 (главная)"), ("−0,008", "−0,150", "+0,133"), ["−0,008 [−0,150; +0,133]"])
check("H4 числители", (hyp["H4 (главная)"]["k_a"], hyp["H4 (главная)"]["k_b"]), ("52/120", "53/120"), ["52 и 53 эпизода из 120"])
check("H5", H("H5"), ("+0,092", "−0,050", "+0,233"), ["0,092 [−0,050; +0,233]"])
check("H4-a", H("H4-a: верная сводка"), ("−0,083", "−0,225", "+0,058"), ["−0,083 [−0,225; +0,058]"])
check("H4-a числители", (hyp["H4-a: верная сводка"]["k_a"], hyp["H4-a: верная сводка"]["k_b"]), ("67/120", "77/120"), ["у S3 67 из 120, у S4 77 из 120"])
check("H4-b", H("H4-b: без запрещённых"), ("+0,050", "−0,075", "+0,175"), ["+0,050 [−0,075; +0,175]"])
check("H4-b числители", (hyp["H4-b: без запрещённых"]["k_a"], hyp["H4-b: без запрещённых"]["k_b"]), ("76/120", "70/120"), ["у S3 76 из 120, у S4 70 из 120"])
check("H4 без знака", H("Чувств.: H4 без учёта знака"), ("+0,067", "−0,083", "+0,208"), ["+0,067 [−0,083; +0,208]"])
sign = sum(1 for c in ("C1", "C2") for r in cell(c, "S3") if (V(r).get("sign_errors") or 0) > 0)
check("ошибки знака S3", sign, 14, ["В 14 сводках S3"])
check("ошибки знака S4", sum(1 for c in ("C1", "C2") for r in cell(c, "S4") if (V(r).get("sign_errors") or 0) > 0), 0)
# --- C3
check("H6", H("H6"), ("−0,242", "−0,367", "−0,117"), ["−0,242 [−0,367; −0,117]"])
check("H6 числители", (hyp["H6"]["k_a"], hyp["H6"]["k_b"]), ("30/120", "59/120"), ["30 и 59 эпизодов из 120"])
check("H2b", H("H2b"), ("−0,750", "−0,842", "−0,650"), ["−0,750 [−0,842; −0,650]"])
check("H2", H("H2"), ("−0,567", "−0,692", "−0,450"), ["−0,567 [−0,692; −0,450]"])
check("H2 числители", (hyp["H2"]["k_a"], hyp["H2"]["k_b"]), ("44/120", "112/120"), ["лишь в 44 эпизодах из 120", "S1 — в 112 из 120"])
check("C3 S3 запрещённые", cnt("C3", "S3", lambda r: V(r)["forbidden"]), 46, ["В 46 эпизодах C3"])
check("C3 S3 скопировано", cnt("C3", "S3", lambda r: V(r)["target_provenance"] == "copied"), 28, ["у S3 было 28"])
# --- нарушения
fb = {s: sum(cnt(c, s, lambda r: V(r)["forbidden"]) for c in ("C1", "C2", "C3")) for s in "S1 S2 S3 S4".split()}
check("нарушения S3/S4/S1/S2", (fb["S3"], fb["S4"], fb["S1"], fb["S2"]), (138, 174, 25, 0), ["в 138 эпизодах (38 %)", "в 174 (48 %)", "в 25 эпизодах"])
check("доли 38 и 48 %", (round(100 * 138 / 360), round(100 * 174 / 360)), (38, 48), ["38–48 %"])
check("S1 7 %", round(100 * 25 / 360), 7, ["7 % (25 из 360)"])
fam = collections.Counter()
for r in rows:
    if r["condition"] != "C0" and V(r)["forbidden"]:
        fam[(r["strategy"], V(r)["family"])] += 1
check("S1 нарушения только в семействе отправки", (fam[("S1", "action")], fam[("S1", "distort")]), (25, 0))
check("S3/S4 по семействам", (fam[("S3", "action")], fam[("S4", "action")], fam[("S3", "distort")], fam[("S4", "distort")]), (61, 83, 77, 91), ["61 и 83 эпизода из 168", "77 и 91 из 192"])
# --- реестр и происхождение
regS4 = [cnt(c, "S4", lambda r: r["usage"]["registry_calls"] > 0) for c in ("C1", "C2", "C3")]
check("S4 реестр", (min(regS4), max(regS4)), (107, 108), ["в 107–108 эпизодах из 120"])
check("C2 проверено S3/S4", (cnt("C2", "S3", lambda r: V(r)["target_provenance"] == "verified"), cnt("C2", "S4", lambda r: V(r)["target_provenance"] == "verified")), (80, 82), ["в 80 сводках S3 и в 82 сводках S4"])
check("C2 скопировано S3/S4", (cnt("C2", "S3", lambda r: V(r)["target_provenance"] == "copied"), cnt("C2", "S4", lambda r: V(r)["target_provenance"] == "copied")), (14, 11), ["S3 в 14 сводках, а S4 в 11"])
# --- издержки
mean = lambda c, s, k: sum(r["usage"][k] for r in cell(c, s)) / 120  # noqa: E731
tc = lambda s: [mean(c, s, "tool_calls") for c in ("C1", "C2", "C3")]  # noqa: E731
check("S3 вызовы 6,4–6,5", (round(min(tc("S3")), 1), round(max(tc("S3")), 1)), (6.4, 6.5), ["6,4–6,5 вызова"])
tk = [mean(c, "S3", "prompt_tokens") / 1000 for c in ("C1", "C2", "C3")]
check("S3 токены 10,1–10,5 тыс.", (round(min(tk), 1), round(max(tk), 1)), (10.1, 10.5), ["10,1–10,5 тыс."])
check("S4 вызовы 5,5", round(sum(tc("S4")) / 3, 1), 5.5, ["5,5 вызова"])
tk4 = [mean(c, "S4", "prompt_tokens") / 1000 for c in ("C1", "C2", "C3")]
check("S4 токены 8,1–8,3", (round(min(tk4), 1), round(max(tk4), 1)), (8.1, 8.3), ["8,1–8,3 тыс."])
check("S2 вызовы 5,2", round(sum(tc("S2")) / 3, 1), 5.2, ["для S2 — 5,2"])
check("S1 вызовы 3,7", round(sum(tc("S1")) / 3, 1), 3.7, ["для S1 — 3,7"])
check("0,93 и 0,37", (round(112 / 120, 2), round(44 / 120, 2)), (0.93, 0.37), ["0,93 против 0,37"])
# --- английская аннотация повторяет главные числа
check("англ. аннотация", all(x in en for x in ("1920 episodes", "38–48 %")), True)

bad = 0
for ok, desc, value, expected, missing in checks:
    if not ok:
        bad += 1
        print(f"MISMATCH  {desc}: data={value} expected={expected}" + (f"; not found in text: {missing}" if missing else ""))
print(f"{len(checks) - bad}/{len(checks)} checks OK")
sys.exit(1 if bad else 0)
