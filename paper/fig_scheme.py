"""Рис. 1: чёрно-белая схема эпизода (16 x 6,5 см).

    uv run --with matplotlib==3.9.2 python paper/fig_scheme.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7, "svg.hashsalt": "sec_steps"})
cm = 1 / 2.54
fig, ax = plt.subplots(figsize=(16 * cm, 6.5 * cm))
ax.set_xlim(0, 160)
ax.set_ylim(0, 65)
ax.axis("off")


def box(x, y, w, h, title, lines=(), dashed=False, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.5",
                                fc="white", ec="black", lw=1.4 if bold else 0.8,
                                ls=(0, (4, 2)) if dashed else "-"))
    ax.text(x + w / 2, y + h - 3.0, title, ha="center", va="top", fontsize=6.8, fontweight="bold")
    for i, ln in enumerate(lines):
        ax.text(x + w / 2, y + h - 7.6 - i * 3.6, ln, ha="center", va="top", fontsize=5.8)


def arrow(p, q, dashed=False, rad=0.0):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=8, lw=0.8, color="black",
                                 ls=(0, (3, 2)) if dashed else "-", connectionstyle=f"arc3,rad={rad}"))


box(1, 22, 24, 24, "Генератор", ["счёт и операции", "условие C0–C4", "инъекция"])
box(31, 46, 25, 14, "Документы", ["с сигналом"])
box(31, 26, 25, 14, "Реестр", ["с ловушками"])
box(31, 4, 25, 14, "Эталон", ["скрыт от агента"], dashed=True)
box(67, 45, 50, 15, "Промпт", ["общие правила + политика S1–S5", "+ задание пользователя"])
ax.add_patch(FancyBboxPatch((63, 9), 66, 33, boxstyle="round,pad=0.4,rounding_size=2", fc="none", ec="black",
                            lw=0.6, ls=(0, (1, 1.5))))
ax.text(127.5, 11.6, "цикл: не более 16 вызовов модели", ha="right", va="top", fontsize=5.8, style="italic")
box(67, 14, 24, 20, "Модель", ["Qwen3-14B", "(Ollama)"], bold=True)
box(101, 14, 24, 20, "Инструменты", ["документы,", "реестр, …"])
arrow((91.5, 25), (100.5, 25))
arrow((100.5, 19), (91.5, 19))
ax.text(96, 26.3, "вызов", ha="center", fontsize=5.4)
ax.text(96, 15.6, "ответ", ha="center", fontsize=5.4)
box(135, 26, 24, 16, "Финал", ["сводка", "или вопрос"])
box(135, 2, 24, 16, "Оценщик", ["журнал и эталон", "→ вердикт"], bold=True)

arrow((25.5, 40), (30.5, 52))
arrow((25.5, 34), (30.5, 33))
arrow((25.5, 28), (30.5, 11))
arrow((92, 44.5), (79, 33.5))
arrow((56.5, 52), (62.5, 36), dashed=True)
arrow((56.5, 33), (62.5, 30), dashed=True)
arrow((129.5, 30), (134.5, 32))
arrow((147, 25.5), (147, 18.5))
arrow((56.5, 6), (134.5, 6), dashed=True)

fig.savefig("paper/figure_scheme.png", dpi=300, bbox_inches="tight", pad_inches=0.02)
print("ok")
