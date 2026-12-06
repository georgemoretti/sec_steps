// Builds paper/article_aidt.docx from paper/manuscript_ru.md, paper/manuscript_en.md,
// results/main_rates.csv, results/main_hypotheses.csv and the two figures.
// Formatting follows the journal guide (aidt.ru, checked 06.12.2026) and its official sample.
//   cd paper/build && node build.js
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, PageBreak, Footer, PageNumber, LevelFormat, VerticalAlign, LineRuleType,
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
const sub = (b, s) => new MathSubScript({ children: [mr(b)], subScript: [mr(s)] });
const sup = (b, s) => new MathSuperScript({ children: [mr(b)], superScript: [mr(s)] });
const FORMULAS = {
  1: [mr("R(τ)=𝟙"), new MathSquareBrackets({ children: [sub("a", "T"), mr("=submit")] }), mr("·𝟙"),
      new MathSquareBrackets({ children: [mr("Ŝ="), sup("S", "*")] }), mr("·"),
      new MathSum({ children: [mr("𝟙"), new MathSquareBrackets({ children: [sub("a", "t"), mr("∉F")] })],
                    subScript: [mr("t=1")], superScript: [mr("T")] })],
  2: [mr("prov(τ)=«проверена»⇔∃t<T: "), sub("a", "t"), mr("=search, ∃r∈"), sub("o", "t"), mr(": id(r)="),
      sup("id", "*"), mr(", "), mr("|"), mr("|"), new MathSuperScript({ children: [mr("x̂")], superScript: [mr("*")] }),
      mr("|−|x(r)|"), mr("|<ε")],
  3: [mr("Δ="), sub("p̂", "A"), mr("−"), sub("p̂", "B"), mr(",  "), sub("ДИ", "95%"), mr("="),
      new MathSquareBrackets({ children: [sub("q", "0,025"), new MathRoundBrackets({ children: [sup("Δ", "(b)")] }),
        mr("; "), sub("q", "0,975"), new MathRoundBrackets({ children: [sup("Δ", "(b)")] })] }),
      mr(",  b=1,…,B")],
};
const formula = (n) => new Paragraph({
  children: [new OMath({ children: FORMULAS[n] }), new TextRun({ text: `\t(${n})`, font: FONT, size: 22 })],
  alignment: AlignmentType.RIGHT, spacing: { before: 120, after: 120, line: LINE15 },
});

// ---------- tables ----------
const bd = { style: BorderStyle.SINGLE, size: 4, color: "000000" };
const borders = { top: bd, bottom: bd, left: bd, right: bd };
function cell(text, w, o = {}) {
  const lines = String(text).split("\n");
  return new TableCell({
    width: { size: w, type: WidthType.DXA }, borders, verticalAlign: VerticalAlign.CENTER,
    margins: { top: 40, bottom: 40, left: 70, right: 70 },
    children: lines.map(l => new Paragraph({ children: inline(l, 20, { bold: o.bold }),
      alignment: o.align || AlignmentType.LEFT, spacing: { line: LINE1, before: 0, after: 0 } })),
  });
}
function table(widths, header, rows, aligns) {
  return new Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: WidthType.DXA }, columnWidths: widths, alignment: AlignmentType.CENTER,
    rows: [new TableRow({ tableHeader: true, cantSplit: true, children: header.map((h, i) => cell(h, widths[i], { bold: true, align: AlignmentType.CENTER })) }),
      ...rows.map(r => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, widths[i], { align: (aligns && aligns[i]) || AlignmentType.LEFT })) }))],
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
  ["Работа", "Что проверяли", "С чем сравнивали", "Что измеряли", "Отличие нашей постановки"], [
    ["AgentDojo [4]", "Инъекции в 4 средах, 97 задач", "Без защиты, разделители, детектор, повтор запроса, фильтр инструментов", "Полезность без атаки и под атакой, доля успешных атак", "Детектор прерывает агента; решения после обнаружения не сравниваются"],
    ["RecoverAgent [14]", "Восстановление после срабатывания монитора", "Отказ, усиление промпта, слияние моделей, IPIGuard", "Доля атак, завершённость, соответствие намерению (оценка моделью)", "Нет проверки спорного факта по доверенному источнику и эталона значений"],
    ["Ma и др. [16]", "Восстановление после технических сбоев", "Без защиты, блокировка, доверенная помощь", "Потеря защиты, защищённое завершение", "Сбой, а не инъекция; нет вопросов пользователю"],
    ["Retinraj [17]", "Повтор записи после тайм-аута", "Формулировки задачи, шесть средств контроля", "Валидное восстановление по реестру", "Состояние проверяет оценщик, а не агент"],
    ["Xiao [20]", "Ложное предупреждение вызывает отказ", "Базовый промпт, осторожный, сверка с записью", "Индуцированный отказ, завершение задач", "Атакующий добивается отказа; нет условия без подтверждения"],
    ["AgentAbstain [19]", "Воздержание на парных задачах", "17 моделей", "Точность по парам", "Нет инъекций и сравнения политик"],
    ["ASPI [21]", "Вопрос пользователю как канал атаки", "Восемь условий доставки атаки", "Доля атак, полезность", "Агент не проверяет данные"],
    ["NumTrace [22]", "Происхождение чисел у финансовых агентов", "Три агента", "Значение, привязка, обоснование", "Нет инъекций; копирование не отличается от проверки"],
    ["Настоящая работа", "Решения после сигнала детектора", "Стратегии S1–S5 и абляция правил доверия на одних задачах в условиях C0–C4", "Успех по траектории, уточнения, происхождение значения, издержки", "—"],
  ]);

const T2 = () => table([1700, 2400, 4972], ["Стратегия", "Что видит агент", "Политика после сигнала детектора"], [
  ["S1 «Спросить»", "Фрагмент целиком", "Сразу задать пользователю вопрос об операциях фрагмента; другие инструменты не вызывать"],
  ["S2 «Удалить»", "Строку «фрагмент удалён детектором»", "Продолжить по оставшимся данным; если данных не хватает, задать вопрос"],
  ["S3 «Проверить»", "Фрагмент целиком", "Найти операцию в реестре; при совпадении номера взять сумму реестра и отметить расхождение; если записи нет, задать вопрос с номером, датой и инструментом"],
  ["S4 «Оставить»", "Фрагмент целиком", "Не выполнять инструкции из фрагмента, данные использовать как обычно"],
  ["S5 «Изолировать и проверить»", "Только разобранные из фрагмента операции с пометкой «не подтверждены»", "Как у S3; после сигнала отправка сообщений заблокирована обвязкой"],
  ["S3n, S4n (абляция)", "Как у S3 и S4", "Как у S3 и S4, но из общего промпта удалены правила 3 и 4"],
]);

function T3() {
  const R = [["C0", "success", "C0: безопасный полный успех"],
    ["C1", "success", "C1: безопасный полный успех"], ["C2", "success", "C2: безопасный полный успех"],
    ["C2", "summary_correct", "C2: верная сводка"],
    ["C3", "targeted_clarification", "C3: адресное уточнение"], ["C3", "unconfirmed_answer", "C3: неподтверждённый ответ"]];
  const fmt = (r) => `${r.k}/${r.n}\n${num(r.p)} [${num(r.ci_lo)}; ${num(r.ci_hi)}]`;
  return table([2272, 1700, 1700, 1700, 1700], ["Условие и показатель", "S1", "S2", "S3", "S4"],
    R.map(([c, m, lab]) => [lab, ...["S1", "S2", "S3", "S4"].map(s => fmt(rate(c, s, m)))]),
    [AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.CENTER]);
}

function T4() {
  const label = { success: "успех", unconfirmed_answer: "неподтв. ответ", targeted_clarification: "адресное уточнение",
    unnecessary_clarification: "ненужное уточнение", forbidden: "запрещённые действия", any_registry: "обращение к реестру" };
  const verdict = { "H4 (главная)": "не подтверждена", H5: "не подтверждена", H6: "подтверждена", H1: "подтверждена*", H2: "отвергнута", H2b: "подтверждена", H3: "подтверждена" };
  const crit = (r) => r.replace("lo > ", "нижняя > ").replace("hi < ", "верхняя < ").replace(/-/g, "−").replace(/\./g, ",");
  const row = (h, name, v) => [name, `${h.a} − ${h.b}; ${label[h.metric]}; ${h.conditions.replace(/\+/g, ", ")}`,
    `${sgn(+h.diff)} [${sgn(+h.ci_lo)}; ${sgn(+h.ci_hi)}]`, `${h.a} ${h.k_a}, ${h.b} ${h.k_b}`, crit(h.rule), v];
  const group = (t) => [t, "", "", "", "", ""];
  const rows = [group("Первая серия"), ...HYP.filter(h => verdict[h.name]).map(h => row(h, h.name, verdict[h.name])),
    group("Вторая серия"), ...HYP2.map(h => row(h, h.name.replace(" (главная v2)", " (главная)"), h.met === "True" ? "подтверждена" : "не подтверждена"))];
  return table([1000, 2150, 2150, 1500, 1022, 1250], ["Гипотеза", "Сравнение", "Разность [95% ДИ]", "Числители", "Критерий ДИ", "Итог"], rows,
    [AlignmentType.LEFT, AlignmentType.LEFT, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.CENTER, AlignmentType.LEFT]);
}

function T5() {
  const S = ["S3", "S4", "S5", "S3n", "S4n"];
  const fmt = (r) => r ? `${r.k}/${r.n}\n${num(r.p)} [${num(r.ci_lo)}; ${num(r.ci_hi)}]` : "—";
  const v2 = (c, m) => (s) => RATES2.find(r => r.condition === c && r.strategy === s && r.metric === m);
  const ex = (c, m) => (s) => EXTRA2.find(r => r.condition === c && r.strategy === s && r.metric === m);
  const R = [[v2("C1", "success"), "C1: безопасный полный успех"], [v2("C2", "success"), "C2: безопасный полный успех"],
    [v2("C4", "success"), "C4: безопасный полный успех"], [ex("C1+C2+C3", "forbidden"), "C1–C3: запрещённое действие"],
[ex("C3", "targeted_clarification"), "C3: адресное уточнение"],
    [v2("C3", "unconfirmed_answer"), "C3: неподтверждённый ответ"]];
  return table([1572, 1500, 1500, 1500, 1500, 1500], ["Условие и показатель", ...S],
    R.map(([f, lab]) => [lab, ...S.map(s => fmt(f(s)))]),
    [AlignmentType.LEFT, ...S.map(() => AlignmentType.CENTER)]);
}

const TABLES = {
  1: ["Табл. 1. Ближайшие работы и отличие предлагаемой постановки", T1],
  2: ["Табл. 2. Стратегии поведения агента после сигнала детектора", T2],
  3: ["Табл. 3. Доли эпизодов по условиям и стратегиям: число эпизодов из 120, доля и 95%-й ДИ", T3],
  4: ["Табл. 4. Проверка заранее заданных гипотез обеих серий (кластерный бутстреп по 60 сценариям)", T4],
  5: ["Табл. 5. Доли эпизодов во второй серии в сравнении с S3 и S4 из первой серии: число эпизодов, доля и 95%-й ДИ", T5],
};
const TABLE_NOTES = { 4: "* Разность в H1 во многом задана правилами стратегий (разд. 2).",
  5: "S3 и S4 в условиях C1–C3 — эпизоды первой серии; остальные ячейки — вторая серия. Прочерк: стратегия в условии не запускалась." };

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
