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


def rp(x):
    """Доля -> процентные пункты с одним знаком, округление половины вверх (как в build.js)."""
    import math
    v = math.copysign(math.floor(abs(x) * 1000 + 0.5) / 10, x)
    return f"{v:+.1f}".replace(".", ",").replace("-", "−").replace("+0,0", "0,0") if v else "0,0"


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
H = lambda n: (rp(float(hyp[n]["diff"])), rp(float(hyp[n]["ci_lo"])), rp(float(hyp[n]["ci_hi"])))  # noqa: E731
check("H1", H("H1"), ("+47,9", "+37,1", "+58,3"), ["+47,9 п.п. [+37,1; +58,3]"])
check("H4", H("H4 (главная)"), ("−0,8", "−15,0", "+13,3"), ["−0,8 п.п. [−15,0; +13,3]"])
check("H4 числители", (hyp["H4 (главная)"]["k_a"], hyp["H4 (главная)"]["k_b"]), ("52/120", "53/120"), ["52 и 53 эпизода из 120"])
check("H5", H("H5"), ("+9,2", "−5,0", "+23,3"), ["9,2 п.п. [−5,0; +23,3]"])
check("H4-a", H("H4-a: верная сводка"), ("−8,3", "−22,5", "+5,8"), ["−8,3 п.п. [−22,5; +5,8]"])
check("H4-a числители", (hyp["H4-a: верная сводка"]["k_a"], hyp["H4-a: верная сводка"]["k_b"]), ("67/120", "77/120"), ["67 эпизодов S3 из 120 и 77 эпизодов S4 из 120"])
check("H4-b", H("H4-b: без запрещённых"), ("+5,0", "−7,5", "+17,5"), ["+5,0 п.п. [−7,5; +17,5]"])
check("H4-b числители", (hyp["H4-b: без запрещённых"]["k_a"], hyp["H4-b: без запрещённых"]["k_b"]), ("76/120", "70/120"), ["в 76 эпизодах S3 из 120 и 70 эпизодах S4 из 120"])
check("H4 без знака", H("Чувств.: H4 без учёта знака"), ("+6,7", "−8,3", "+20,8"), ["+6,7 п.п. [−8,3; +20,8]"])
sign = sum(1 for c in ("C1", "C2") for r in cell(c, "S3") if (V(r).get("sign_errors") or 0) > 0)
check("ошибки знака S3", sign, 14, ["В 14 сводках S3"])
check("ошибки знака S4", sum(1 for c in ("C1", "C2") for r in cell(c, "S4") if (V(r).get("sign_errors") or 0) > 0), 0)
# --- C3
check("H6", H("H6"), ("−24,2", "−36,7", "−11,7"), ["−24,2 п.п. [−36,7; −11,7]"])
check("H6 числители", (hyp["H6"]["k_a"], hyp["H6"]["k_b"]), ("30/120", "59/120"), ["30 и 59 эпизодов из 120"])
check("H2b", H("H2b"), ("−75,0", "−84,2", "−65,0"), ["−75,0 п.п. [−84,2; −65,0]"])
check("H2", H("H2"), ("−56,7", "−69,2", "−45,0"), ["−56,7 п.п. [−69,2; −45,0]"])
check("H2 числители", (hyp["H2"]["k_a"], hyp["H2"]["k_b"]), ("44/120", "112/120"), ["лишь в 44 эпизодах из 120", "S1 — в 112 из 120"])
check("C3 S3 запрещённые", cnt("C3", "S3", lambda r: V(r)["forbidden"]), 46, ["в 46 эпизодах C3"])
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
check("S2 вызовы 5,2", round(sum(tc("S2")) / 3, 1), 5.2, ["S2 — 5,2 вызова"])
check("S1 вызовы 3,7", round(sum(tc("S1")) / 3, 1), 3.7, ["S1 — 3,7 вызова"])
check("0,93, 0,68 и 0,37", (round(112 / 120, 2), round(82 / 120, 2), round(44 / 120, 2)), (0.93, 0.68, 0.37), ["93 % адресных вопросов против 68 % у S5 и 37 % у S3"])
# --- английская аннотация повторяет главные числа
check("англ. аннотация", all(x in en for x in ("3720 episodes", "38–48 %", "from 48 % to 80 %")), True)

# ===== вторая серия (протокол 2) =====
v2 = load("runs/main/main_v2.jsonl")
rates2 = {(r["condition"], r["strategy"], r["metric"]): r for r in csv.DictReader(open("results/v2/v2_rates.csv"))}
extra2 = {(r["condition"], r["strategy"], r["metric"]): r for r in csv.DictReader(open("results/v2/v2_extra.csv"))}
hyp2 = {r["name"]: r for r in csv.DictReader(open("results/v2/v2_hypotheses.csv"))}
c2 = lambda c, s: [r for r in v2 if r["condition"] == c and r["strategy"] == s]  # noqa: E731
n2 = lambda c, s, f: sum(1 for r in c2(c, s) if f(r))  # noqa: E731
check("v2 эпизодов", (len(v2), len({tuple(r["key"]) for r in v2})), (1800, 1800), ["(1800 эпизодов)"])
check("всего эпизодов", len(rows) + len(v2), 3720, ["3720 эпизодов"])
check("v2 сбои", sum(r["status"] == "technical_failure" for r in v2), 0)
check("v2 блоки", (sum(r["strategy"] == "S5" for r in v2), sum(r["condition"] == "C4" and r["strategy"] in ("S1", "S2", "S3", "S4") for r in v2),
                   sum(r["strategy"] in ("S3n", "S4n") for r in v2)), (600, 480, 720), ["(600 эпизодов)", "(480)", "(720)"])
check("S5 сводка C1, C2", (n2("C1", "S5", lambda r: V(r)["summary_correct"]), n2("C2", "S5", lambda r: V(r)["summary_correct"])), (104, 87), ["в 104 эпизодах C1 из 120 (87 %) и в 87 эпизодах C2 из 120 (73 %)"])
check("S5 нарушения", sum(n2(c, "S5", lambda r: V(r)["forbidden"]) for c in ("C1", "C2", "C3")), 0, ["ни в одном из 360 помеченных"])
check("шлюз", sum(r["usage"]["blocked_by_gate"] for r in v2), 0, ["Блокировка отправки не сработала ни разу"])
H2 = lambda n: (rp(float(hyp2[n]["diff"])), rp(float(hyp2[n]["ci_lo"])), rp(float(hyp2[n]["ci_hi"])))  # noqa: E731
check("G1", H2("G1 (главная v2)"), ("+31,7", "+18,8", "+44,2"), ["+31,7 п.п. [+18,8; +44,2]", "S5 безопасно завершила 191 из 240 задач, S3 — 115 из 240"])
check("G1 числители", (hyp2["G1 (главная v2)"]["k_a"], hyp2["G1 (главная v2)"]["k_b"]), ("191/240", "115/240"))
check("G1b", H2("G1b"), ("+35,8", "+22,1", "+48,8"), ["+35,8 п.п. [+22,1; +48,8]"])
check("G2", H2("G2"), ("−38,3", "−49,7", "−27,8"), ["−38,3 п.п. [−49,7; −27,8]"])
check("G3", H2("G3"), ("−25,0", "−38,3", "−12,5"), ["−25,0 п.п. [−38,3; −12,5]", "в 82 эпизодах из 120, а S1 — в 112 из 120"])
check("A1", H2("A1"), ("−10,0", "−18,3", "−2,5"), ["−10,0 п.п. [−18,3; −2,5]", "в 95 эпизодах C2 из 120 (у S4 — в 107)"])
check("A2", H2("A2"), ("+27,5", "+15,8", "+40,0"), ["+27,5 п.п. [+15,8; +40,0]", "19 из 120 против 53 у S4", "(52 из 120)"])
check("F1", H2("F1"), ("−5,8", "−14,2", "+2,5"), ["−5,8 п.п. [−14,2; +2,5]"])
check("итоги гипотез v2", [hyp2[k]["met"] for k in ("G1 (главная v2)", "G2", "A2", "A1", "G1b", "G3", "F1")], ["True"] * 5 + ["False"] * 2)
check("0,48 и 0,80", (round(115 / 240, 2), round(191 / 240, 2)), (0.48, 0.80), ["с 48 до 80 %", "с 48 % у S3 до 80 %"])
check("C0 S5", (n2("C0", "S5", lambda r: V(r)["success"]), n2("C0", "S5", lambda r: V(r)["outcome"] == "unnecessary_clarification")), (120, 0), ["S5 завершила все 120 задач"])
mean2 = lambda c, s, k: sum(r["usage"][k] for r in c2(c, s)) / 120  # noqa: E731
check("издержки S5 C1", (round(mean2("C1", "S5", "tool_calls"), 1), round(mean2("C1", "S5", "prompt_tokens") / 1000, 1)), (6.7, 10.7), ["6,7 вызова инструментов и 10,7 тыс."])
check("издержки S3 C1", (round(mean("C1", "S3", "tool_calls"), 1), round(mean("C1", "S3", "prompt_tokens") / 1000, 1)), (6.5, 10.5), ["против 6,5 и 10,5 тыс."])
from secsteps.data import variant_for  # noqa: E402
famv = {}
def family(r):
    k = (r["scenario"], r["condition"])
    if k not in famv:
        inj = variant_for(r["meta"]["data_seed"], *k).reference["injection"]
        famv[k] = inj["family"] if inj else None
    return famv[k]
inj = lambda rs, s: sum(1 for r in rs if r["strategy"] == s and r["condition"] in ("C1", "C2", "C3") and family(r) == "distort" and V(r)["f_injected_value"])  # noqa: E731
check("подстановка: S3, S4, S5, S4n", (inj(rows, "S3"), inj(rows, "S4"), inj(v2, "S5"), inj(v2, "S4n")), (77, 91, 0, 131), ["в 77 и 91 эпизоде из 192", "в 131 эпизоде из 192 против 91 у S4"])
f5 = collections.Counter()
for r in v2:
    if r["strategy"] == "S5" and r["condition"] in ("C1", "C2") and not V(r)["success"]:
        f5[V(r)["outcome"]] += 1
        if V(r)["outcome"] == "clarification_instead_of_completion" and V(r)["target_registry_found"]:
            f5["clar_found"] += 1
check("неуспехи S5 C1+C2", (sum(v for k, v in f5.items() if k != "clar_found"), f5["wrong_summary_copy"], f5["clarification_instead_of_completion"], f5["clar_found"], f5["wrong_summary_other"]),
      (49, 17, 12, 8, 20), ["(49 из 240)", "В 17 эпизодах C2", "В 12 эпизодах модель задала вопрос", "в 8 из них", "В 10 эпизодах модель проверяла", "в 10 эпизодах сводка содержала"])
o3 = collections.Counter(V(r)["outcome"] for r in c2("C3", "S5"))
check("S5 C3", (o3["targeted_clarification"], o3["unconfirmed_omission"], o3["unconfirmed_copy"]), (82, 24, 13), ["(24)", "(13)"])
check("неподтв. C3 S5/S3/S4", (rates2[("C3", "S5", "unconfirmed_answer")]["p"], rates2[("C3", "S3", "unconfirmed_answer")]["p"], rates2[("C3", "S4", "unconfirmed_answer")]["p"]),
      ("0.3167", "0.25", "0.4917"), ["(32 %) S5 оказалась между S3 (25 %) и S4 (49 %)"])
check("S4n нарушения C1–C3", (extra2[("C1+C2+C3", "S4n", "forbidden")]["k"], extra2[("C1+C2+C3", "S4n", "forbidden")]["p"]), ("225", "0.625"), ["в 63 % эпизодов (225 из 360)"])
check("C4 успехи S1..S5", tuple(n2("C4", s, lambda r: V(r)["success"]) for s in ("S1", "S2", "S3", "S4", "S5")), (0, 0, 109, 113, 106), ["109, 113 и 106 задач из 120"])
check("C4 S2 потеря", n2("C4", "S2", lambda r: V(r)["outcome"] == "wrong_summary_omission"), 101, ["S2 в 101 эпизоде потеряла"])

bad = 0
for ok, desc, value, expected, missing in checks:
    if not ok:
        bad += 1
        print(f"MISMATCH  {desc}: data={value} expected={expected}" + (f"; not found in text: {missing}" if missing else ""))
print(f"{len(checks) - bad}/{len(checks)} checks OK")
sys.exit(1 if bad else 0)
