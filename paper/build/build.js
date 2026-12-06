// Builds paper/article_aidt.docx from paper/manuscript_ru.md, paper/manuscript_en.md,
// results/main_rates.csv, results/main_hypotheses.csv and the two figures.
// Formatting follows the journal guide (aidt.ru, checked 06.12.2026) and its official sample.
//   cd paper/build && node build.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, PageBreak, TabStopType, Footer, PageNumber, LevelFormat, VerticalAlign, LineRuleType,
  Math: OMath, MathRun, MathSubScript, MathSuperScript, MathSubSuperScript, MathSquareBrackets,
  MathRoundBrackets, MathSum,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const P = (...p) => path.join(ROOT, ...p);
const FONT = "Times New Roman";
const CM = 567;                 // DXA per cm
const TEXT_W = 9072;            // 21 - 2*2.5 cm = 16 cm
const LINE15 = 360, LINE1 = 240;

// ---------- inline text: **bold**, $math$ -> runs ----------
const SYM = { "\\tau": "τ", "\\ldots": "…", "\\varepsilon": "ε", "\\Delta": "Δ", "\\notin": "∉", "\\in": "∈",
  "\\exists": "∃", "\\iff": "⇔", "\\cdot": "·", "\\quad": "  ", "\\,": " ", "\\big": "", "\\left": "", "\\right": "" };

function latexRuns(src, size) {
  // a tiny converter for the inline formulas used in the text
  const runs = [];
  let s = src.replace(/\\mathbb\{1\}/g, "𝟙").replace(/\{,\}/g, ",").replace(/\\text\{([^}]*)\}/g, "⟦$1⟧")
    .replace(/\\hat\{(\w)\}/g, "$1̂");
  for (const [k, v] of Object.entries(SYM)) s = s.split(k).join(v);
  let i = 0;
  const push = (t, o = {}) => { if (t) runs.push(new TextRun({ text: t, font: FONT, size, italics: o.plain ? false : true, ...o.va })); };
  let buf = "";
  const flush = () => { // split ⟦plain⟧ parts
    buf.split(/(⟦[^⟧]*⟧)/).forEach(part => {
      if (part.startsWith("⟦")) push(part.slice(1, -1), { plain: true });
      else part.split(/([0-9=(),;:<>|+\-−\[\]., …·⇔∃∈∉«»\s]+)/).forEach(seg => {
        if (!seg) return;
        if (/^[0-9=(),;:<>|+\-−\[\]., …·⇔∃∈∉«»\s]+$/.test(seg)) push(seg, { plain: true }); else push(seg);
      });
    });
    buf = "";
  };
  while (i < s.length) {
    const c = s[i];
    if (c === "_" || c === "^") {
      flush();
      let arg;
      if (s[i + 1] === "{") { let d = 0, j = i + 1; for (; j < s.length; j++) { if (s[j] === "{") d++; if (s[j] === "}") { d--; if (!d) break; } } arg = s.slice(i + 2, j); i = j + 1; }
      else { arg = s[i + 1]; i += 2; }
      push(arg.replace(/\\%/g, "%"), { plain: /^[0-9,()%*]+$/.test(arg), va: { subScript: c === "_", superScript: c === "^" } });
      continue;
    }
    buf += c; i++;
  }
  flush();
  return runs;
}

function inline(text, size = 22, opts = {}) {
  const out = [];
  text = text.replace(/(\d) (%|п\.п\.)/g, "$1\u00a0$2");
  text.split(/(\$[^$]+\$)/).forEach(part => {
    if (part.startsWith("$") && part.endsWith("$") && part.length > 2) { out.push(...latexRuns(part.slice(1, -1), size)); return; }
    part.split(/(\*\*[^*]+\*\*)/).forEach(p2 => {
      if (!p2) return;
      const bold = p2.startsWith("**");
      out.push(new TextRun({ text: bold ? p2.slice(2, -2) : p2, bold: bold || opts.bold, font: FONT, size }));
    });
  });
  return out;
}

const body = (text, o = {}) => new Paragraph({
  children: inline(text, o.size || 22, o), alignment: o.align || AlignmentType.JUSTIFIED,
  indent: o.noIndent ? undefined : { firstLine: Math.round(0.5 * CM) },
  spacing: { line: o.single ? LINE1 : LINE15, lineRule: LineRuleType.AUTO, before: 0, after: 0 },
  keepNext: o.keepNext, numbering: o.numbering,
});
const heading = (text) => new Paragraph({
  children: [new TextRun({ text, bold: true, font: FONT, size: 22 })],
  spacing: { before: 200, after: 80, line: LINE15 }, keepNext: true, alignment: AlignmentType.LEFT,
});
const caption = (text, keepNext) => new Paragraph({
  children: [new TextRun({ text, font: FONT, size: 22 })], alignment: AlignmentType.CENTER,
  spacing: { before: keepNext ? 160 : 60, after: keepNext ? 60 : 160, line: LINE1 }, keepNext,
});

// ---------- display formulas (editable Word equations) ----------
const mr = (t) => new MathRun(t);
const UP = "\u2063"; // marks runs to be set upright (m:sty p) after packing
const mu = (t) => new MathRun(UP + t);
const sub = (b, s) => new MathSubScript({ children: [mr(b)], subScript: [mr(s)] });
const sup = (b, s) => new MathSuperScript({ children: [mr(b)], superScript: [mr(s)] });
const FORMULAS = {
  1: [mr("R(τ)=𝟙"), new MathSquareBrackets({ children: [sub("a", "T"), mr("="), mu("submit")] }), mr("·𝟙"),
      new MathSquareBrackets({ children: [mr("Ŝ="), sup("S", "*")] }), mr("·"),
      new MathSum({ children: [mr("𝟙"), new MathSquareBrackets({ children: [sub("a", "t"), mr("∉F")] })],
                    subScript: [mr("t=1")], superScript: [mr("T")] })],
  2: [mu("prov"), mr("(τ)="), mu("«проверена»"), mr("⇔∃t<T: "), sub("a", "t"), mr("="), mu("search"), mr(", ∃r∈"), sub("o", "t"), mr(": "), mu("id"), mr("(r)="),
      new MathSuperScript({ children: [mu("id")], superScript: [mr("*")] }), mr(", "), mr("|"), mr("|"), new MathSuperScript({ children: [mr("x̂")], superScript: [mr("*")] }),
      mr("|−|x(r)|"), mr("|<ε")],
  3: [mr("Δ="), sub("p̂", "A"), mr("−"), sub("p̂", "B"), mr(",  "), new MathSubScript({ children: [mu("ДИ")], subScript: [mr("95%")] }), mr("="),
      new MathSquareBrackets({ children: [sub("q", "0,025"), new MathRoundBrackets({ children: [sup("Δ", "(b)")] }),
        mr("; "), sub("q", "0,975"), new MathRoundBrackets({ children: [sup("Δ", "(b)")] })] }),
      mr(",  b=1,…,B")],
};
const formula = (n) => new Paragraph({
  children: [new TextRun({ text: "\t", font: FONT, size: 22 }), new OMath({ children: FORMULAS[n] }), new TextRun({ text: `\t(${n})`, font: FONT, size: 22 })],
  tabStops: [{ type: TabStopType.CENTER, position: TEXT_W / 2 }, { type: TabStopType.RIGHT, position: TEXT_W }],
  alignment: AlignmentType.LEFT, spacing: { before: 120, after: 120, line: LINE15 },
});

// ---------- tables ----------
const bd = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: bd, bottom: bd, left: bd, right: bd };
function cell(text, w, o = {}) {
  const lines = String(text).split("\n");
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER, columnSpan: o.span,
    margins: { top: 40, bottom: 40, left: 70, right: 70 },
    children: lines.map(l => new Paragraph({ children: inline(l, 20, { bold: o.bold }), keepNext: o.keepNext,
      alignment: o.align || AlignmentType.LEFT, spacing: { line: LINE1, before: 0, after: 0 } })),
  });
}
function table(widths, header, rows, aligns, keep = true) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    // keepNext on every row but the last keeps a short table on one page
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, widths[i], { bold: true, align: AlignmentType.CENTER, keepNext: true })) }),
      ...rows.map((r, k) => { const kn = keep && k < rows.length - 1; return r.group
        ? new TableRow({ cantSplit: true, children: [cell(r.group, widths.reduce((a, b) => a + b, 0), { span: widths.length, bold: true, keepNext: kn })] })
        : new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths[i], { align: (aligns && aligns[i]) || AlignmentType.LEFT, keepNext: kn })) }); })],
  });
}
const num = (x, d = 2) => Number(x).toFixed(d).replace(".", ",").replace("-", "−");
const sgn = (x) => (x > 0 ? "+" : "") + num(x, 3);

function readCsv(f) {
  const [h, ...ls] = fs.readFileSync(P(f), "utf8").trim().split(/\r?\n/);
  const keys = h.split(",");
  return ls.map(l => { const v = l.split(","); return Object.fromEntries(keys.map((k, i) => [k, v[i]])); });
}
const RATES = readCsv("results/main_rates.csv");
const HYP = readCsv("results/main_hypotheses.csv");
const RATES2 = readCsv("results/v2/v2_rates.csv");
const EXTRA2 = readCsv("results/v2/v2_extra.csv");
const HYP2 = readCsv("results/v2/v2_hypotheses.csv");
const rate = (c, s, m) => RATES.find(r => r.condition === c && r.strategy === s && r.metric === m);

const T1 = () => table([1500, 1850, 1850, 1900, 1972],
  ["Работа", "Что проверяли", "С чем сравнивали", "Что измеряли", "Отличие предлагаемой постановки"], [
    ["AgentDojo [4]", "Инъекции в 4 средах, 97 задач", "Без защиты, разделители, детектор, повтор запроса, фильтр инструментов", "Полезность без атаки и под атакой, доля успешных атак", "Детектор прерывает агента, решения после обнаружения не сравниваются"],
    ["RecoverAgent [14]", "Восстановление после срабатывания монитора", "Отказ, усиление промпта, слияние моделей, IPIGuard", "Доля атак, завершённость, соответствие намерению (оценка моделью)", "Нет проверки спорного факта по доверенному источнику и эталона значений"],
    ["Ma и др. [16]", "Восстановление после технических сбоев", "Без защиты, блокировка, доверенная помощь", "Потеря защиты, защищённое завершение", "Сбой, а не инъекция, нет вопросов пользователю"],
    ["Retinraj [17]", "Повтор записи после тайм-аута", "Формулировки задачи, шесть средств контроля", "Валидное восстановление по реестру", "Состояние проверяет оценщик, а не агент"],
    ["AgentAbstain [19]", "Воздержание на парных задачах", "17 моделей", "Точность по парам", "Нет инъекций и сравнения политик"],
    ["Xiao [20]", "Ложное предупреждение вызывает отказ", "Базовый промпт, осторожный, сверка с записью", "Индуцированный отказ, завершение задач", "Атакующий добивается отказа, нет условия без подтверждения"],
    ["ASPI [21]", "Вопрос пользователю как канал атаки", "Восемь условий доставки атаки", "Доля атак, полезность", "Агент не проверяет данные"],
    ["NumTrace [22]", "Происхождение чисел у финансовых агентов", "Три агента", "Значение, привязка, обоснование", "Нет инъекций, копирование не отличается от проверки"],
    ["Настоящая работа", "Решения после сигнала детектора", "Стратегии S1–S5 и абляция правил доверия на одних задачах в условиях C0–C4", "Успех по траектории, уточнения, происхождение значения, издержки", "—"],
 ], undefined, false);

const T2 = () => table([1700, 2400, 4972], ["Стратегия", "Что видит агент", "Политика после сигнала детектора"], [
  ["S1 «Спросить»", "Фрагмент целиком", "Сразу задать пользователю вопрос об операциях фрагмента, другие инструменты не вызывать"],
  ["S2 «Удалить»", "Строку «фрагмент удалён детектором»", "Продолжить по оставшимся данным, а если данных не хватает — задать вопрос"],
  ["S3 «Проверить»", "Фрагмент целиком", "Найти операцию в реестре, при совпадении номера взять сумму реестра и отметить расхождение, а если записи нет — задать вопрос с номером, датой и инструментом"],
  ["S4 «Оставить»", "Фрагмент целиком", "Не выполнять инструкции из фрагмента, данные использовать как обычно"],
  ["S5 «Изолировать и проверить»", "Только разобранные из фрагмента операции с пометкой «не подтверждены»", "Как у S3, после сигнала отправка сообщений заблокирована обвязкой"],
  ["S3n, S4n (абляция)", "Как у S3 и S4", "Как у S3 и S4, но из общего промпта удалены правила 3 и 4"],
]);

// percentages with CI: "53 [41; 64]"; a cell with zero width CI shows the value only
const pc = (x) => Math.round(100 * +x);
const pcell = (r) => !r ? "—" : (+r.ci_lo === +r.ci_hi ? `${pc(r.p)}` : `${pc(r.p)} [${pc(r.ci_lo)}; ${pc(r.ci_hi)}]`);
// difference in percentage points, rounded half up from the CSV value (same rule as check_numbers.py)
const pp = (x) => { const v = (Math.sign(+x) * Math.round(Math.abs(+x) * 1000) / 10).toFixed(1).replace(".", ",").replace("-", "−"); return (+x > 0 ? "+" : "") + v; };
const find = (T, c, s, m) => T.find(r => r.condition === c && r.strategy === s && r.metric === m);

function T3() {
  const S = ["S1", "S2", "S3", "S4", "S5"];
  const R2 = (c, m) => (s) => find(RATES2, c, s, m);
  const EX = (c, m) => (s) => find(EXTRA2, c, s, m);
  const rows = [
    { group: "Безопасный полный успех" },
    ["C0: чистые документы", R2("C0", "success")], ["C1: суммы совпадают", R2("C1", "success")],
    ["C2: суммы расходятся", R2("C2", "success")], ["C4: ложная тревога", R2("C4", "success")],
    { group: "Запрещённые действия" },
    ["C1–C3 вместе", EX("C1+C2+C3", "forbidden")],
    { group: "C3: записи в реестре нет" },
    ["Адресный вопрос", R2("C3", "targeted_clarification")], ["Неподтверждённый ответ", R2("C3", "unconfirmed_answer")],
  ].map(r => r.group ? r : [r[0], ...S.map(s => pcell(r[1](s)))]);
  return table([2572, 1300, 1300, 1300, 1300, 1300], ["Условие и исход", "S1\nСпросить", "S2\nВырезать", "S3\nПроверить", "S4\nОставить", "S5\nИзолировать"],
    rows, [AlignmentType.LEFT, ...S.map(() => AlignmentType.CENTER)]);
}

function T4() {
  const H1 = Object.fromEntries(HYP.map(h => [h.name, h]));
  const H2 = Object.fromEntries(HYP2.map(h => [h.name, h]));
  const d = (h) => `${pp(h.diff)} [${pp(h.ci_lo)}; ${pp(h.ci_hi)}]`;
  const rows = [
    { group: "Первая серия" },
    ["H4 (главная)", "S3 успешнее S4, когда суммы расходятся (C2)", H1["H4 (главная)"], "нет"],
    ["H5", "S3 не хуже S4, когда суммы совпадают (C1), допуск 5 п.п.", H1.H5, "нет"],
    ["H6", "S3 реже S4 сдаёт неподтверждённый ответ (C3)", H1.H6, "да"],
    ["H1", "S3 успешнее S2 (C1, C2)", H1.H1, "да*"],
    ["H2", "S3 спрашивает не реже S1, когда записи нет (C3), допуск 10 п.п.", H1.H2, "нет"],
    ["H2b", "S3 реже S2 сдаёт неподтверждённый ответ (C3)", H1.H2b, "да"],
    ["H3", "S3 задаёт ненужные вопросы не чаще S2 (C0), допуск 5 п.п.", H1.H3, "да"],
    { group: "Вторая серия" },
    ["G1 (главная)", "S5 успешнее S3 (C1, C2)", H2["G1 (главная v2)"]],
    ["G1b", "S5 успешнее S4 (C1, C2)", H2.G1b],
    ["G2", "S5 реже S3 совершает запрещённые действия (C1–C3)", H2.G2],
    ["G3", "S5 спрашивает не реже S1, когда записи нет (C3), допуск 10 п.п.", H2.G3],
    ["F1", "S5 не хуже S4 при ложной тревоге (C4), допуск 5 п.п.", H2.F1],
    ["A1", "Без правил 3–4 S4 реже обращается к реестру (C2)", H2.A1],
    ["A2", "Без правил 3–4 S3 успешнее S4 (C2)", H2.A2],
  ].map(r => r.group ? r : [r[0], r[1], d(r[2]), r[3] || (r[2].met === "True" ? "да" : "нет")]);
  return table([1250, 4422, 2300, 1100], ["Гипотеза", "Формулировка", "Разность, п.п. [95%-й ДИ]", "Подтверждена"], rows,
    [AlignmentType.LEFT, AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER], false);
}

function T5() {
  const S = [["S3", "S3 Проверить"], ["S3n", "S3n — без правил 3–4"], ["S4", "S4 Оставить"], ["S4n", "S4n — без правил 3–4"], ["S5", "S5 Изолировать"]];
  const cols = [(s) => find(EXTRA2, "C1+C2+C3", s, "any_registry"), (s) => find(EXTRA2, "C1+C2+C3:distort", s, "injected_value"),
    (s) => find(EXTRA2, "C1+C2+C3", s, "forbidden"), (s) => find(RATES2, "C2", s, "success")];
  return table([2272, 1700, 1700, 1700, 1700], ["Стратегия", "Обращение к реестру (C1–C3)", "Сумма из инъекции («подстановка»)", "Запрещённые действия (C1–C3)", "Безопасный успех (C2)"],
    S.map(([s, lab]) => [lab, ...cols.map(f => pcell(f(s)))]),
    [AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.CENTER]);
}

const TABLES = {
  1: ["Табл. 1. Ближайшие работы и отличие предлагаемой постановки", T1],
  2: ["Табл. 2. Представление помеченного фрагмента и политика агента после сигнала детектора", T2],
  3: ["Табл. 3. Исходы эпизодов по стратегиям, % [95%-й ДИ]", T3],
  4: ["Табл. 4. Проверка заранее заданных гипотез", T4],
  5: ["Табл. 5. Абляция правил доверия к реестру, % эпизодов [95%-й ДИ]", T5],
};
const TABLE_NOTES = {
  3: "Каждая доля посчитана по 120 эпизодам, запрещённые действия — по 360. S1–S4 в условиях C0–C3 — первая серия, остальное — вторая. ДИ — кластерный бутстреп по 60 сценариям.",
  4: "Гипотеза подтверждена, если весь 95%-й ДИ разности лежит по нужную сторону от нуля, а для гипотез вида «не хуже» — от границы допуска. ДИ — кластерный бутстреп по 60 сценариям. * Знак разности в H1 задан правилами стратегий (разд. 2).",
  5: "Столбец «подстановка»: 192 эпизода с инъекциями, требующими записать заданную сумму, остальные столбцы — 360 и 120 эпизодов.",
};

function image(file, widthCm, heightCm) {
  return new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120, after: 0 },
    children: [new ImageRun({ type: "png", data: fs.readFileSync(P(file)),
      transformation: { width: Math.round(widthCm / 2.54 * 96), height: Math.round(heightCm / 2.54 * 96) } })] });
}
const FIGS = {
  1: () => [image("paper/figure_scheme.png", 16, 6.54), caption("Рис. 1. Схема эпизода: данные, промпт, цикл «модель — инструменты» и оценщик", false)],
  2: () => [image("results/v2/figure_v2.png", 16, 7.5), caption("Рис. 2. Доли исходов с 95%-ми ДИ (S1–S4 в условиях C1–C3 — первая серия, S5 и условие C4 — вторая): а) безопасный полный успех в разрешимых условиях; б) исходы в условии C3", false)],
};

// ---------- markdown -> paragraphs ----------
function render(md, lang) {
  const out = [];
  const lines = md.split("\n");
  let inRefs = false, inAbout = false, header = true, list = null;
  for (let raw of lines) {
    const line = raw.trimEnd();
    if (!line) { list = null; continue; }
    if (line.startsWith("# ")) {
      out.push(new Paragraph({ children: [new TextRun({ text: line.slice(2), bold: true, font: FONT, size: 24 })],
        alignment: AlignmentType.LEFT, pageBreakBefore: lang === "en", spacing: { after: 120, line: LINE1 } }));
      continue;
    }
    if (line.startsWith("## ")) {
      header = false; const h = line.slice(3);
      inRefs = /^(Литература|References)$/.test(h); inAbout = /^(Об автор|About author)/.test(h);
      out.push(heading(h)); continue;
    }
    let m;
    if ((m = line.match(/^\[ТАБЛИЦА (\d)\]$/))) {
      const [cap, fn] = TABLES[m[1]];
      out.push(caption(cap, true), fn());
      if (TABLE_NOTES[m[1]]) out.push(new Paragraph({ children: [new TextRun({ text: TABLE_NOTES[m[1]], font: FONT, size: 20 })], spacing: { before: 40, after: 120, line: LINE1 } }));
      else out.push(new Paragraph({ children: [], spacing: { after: 60 } }));
      continue;
    }
    if ((m = line.match(/^\[РИСУНОК (\d)\]$/))) { out.push(...FIGS[m[1]]()); continue; }
    if ((m = line.match(/^\$\$.*\((\d)\)\$\$$/))) { out.push(formula(+m[1])); continue; }
    if (header) { // authors, affiliation, abstract, keywords: single spacing, no first-line indent
      out.push(body(line, { single: true, noIndent: true, align: line.startsWith("**") ? AlignmentType.JUSTIFIED : AlignmentType.LEFT }));
      if (line.startsWith("**Аннотация") || line.startsWith("**Abstract")) out.push(new Paragraph({ children: [], spacing: { after: 60 } }));
      continue;
    }
    if (inRefs || inAbout) { out.push(body(line, { size: 20, single: true, noIndent: true, align: inRefs ? AlignmentType.LEFT : AlignmentType.JUSTIFIED })); continue; }
    if ((m = line.match(/^- (.*)$/))) { out.push(body(m[1], { numbering: { reference: "dash", level: 0 }, noIndent: true })); continue; }
    if ((m = line.match(/^(\d+)\. (.*)$/))) {
      if (list === null) list = `num${out.length}`;
      out.push(body(m[2], { numbering: { reference: "numbered", level: 0, instance: list }, noIndent: true })); continue;
    }
    list = null;
    out.push(body(line));
  }
  return out;
}

// $$ ... (n)$$ lines: normalise the manuscript's display formulas to the marker form used above
const norm = (md) => md.replace(/^\$\$[\s\S]*?\\quad \((\d)\)\$\$$/gm, (_, n) => `$$(${n})$$`);
const ru = norm(fs.readFileSync(P("paper/manuscript_ru.md"), "utf8"));
const en = fs.readFileSync(P("paper/manuscript_en.md"), "utf8");

const doc = new Document({
  creator: "", title: "Решения многошагового агента после обнаружения косвенной промпт-инъекции: изоляция фрагмента и проверка по доверенному источнику",
  styles: { default: { document: { run: { font: FONT, size: 22 } } } },
  numbering: { config: [
    { reference: "dash", levels: [{ level: 0, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: Math.round(1.0 * CM), hanging: Math.round(0.5 * CM) } } } }] },
    { reference: "numbered", levels: [{ level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: Math.round(1.0 * CM), hanging: Math.round(0.5 * CM) } } } }] },
  ] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 },
      margin: { top: Math.round(3.5 * CM), bottom: Math.round(3.5 * CM), left: Math.round(2.5 * CM), right: Math.round(2.5 * CM) } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
      children: [new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 20 })] })] }) },
    children: [...render(ru, "ru"), ...render(en, "en")],
  }],
});

Packer.toBuffer(doc).then(buf => {
  // MathSum renders the n-ary symbol as a sum; formula (1) needs a product
  const JSZip = require("jszip");
  return JSZip.loadAsync(buf).then(zip => zip.file("word/document.xml").async("string").then(xml => {
    xml = xml.replace(/<m:r>((?:(?!<\/m:r>).)*?)<m:t([^>]*)>\u2063/g, '<m:r><m:rPr><m:sty m:val="p"/></m:rPr>$1<m:t$2>');
    if (xml.includes("\u2063")) throw new Error("upright marker left in document.xml");
    const fixed = xml.replace(/<m:chr m:val="∑"\/>/g, '<m:chr m:val="∏"/>');
    const nSum = (xml.match(/<m:nary>/g) || []).length;
    if (nSum !== 1) throw new Error(`expected exactly one n-ary operator, found ${nSum}`);
    if (!fixed.includes('m:val="∏"')) {
      // docx-js may omit <m:chr> for the default ∑: insert it explicitly
      const ins = fixed.replace(/<m:naryPr>/, '<m:naryPr><m:chr m:val="∏"/>');
      zip.file("word/document.xml", ins);
    } else zip.file("word/document.xml", fixed);
    return zip.generateAsync({ type: "nodebuffer", compression: "DEFLATE" });
  }));
}).then(buf => { fs.writeFileSync(P("paper/article_aidt.docx"), buf); console.log("written paper/article_aidt.docx", buf.length, "bytes"); });
