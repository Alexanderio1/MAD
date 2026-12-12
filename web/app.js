"use strict";
const $ = (id) => document.getElementById(id);
const colors = ["#04796e", "#d76b30", "#6562ba", "#c39914", "#367cc2", "#ae4078", "#688e2b", "#804539"];
const oxide = (s) => s.replace(/\d/g, (d) => "₀₁₂₃₄₅₆₇₈₉"[d]);
const num = (v, digits = 3) => (v == null ? "—" : v.toFixed(digits).replace(".", ","));
const dot = (i) => `<i class="dot" style="background:${colors[i]}"></i>`;
const methods = ["km", "hc"];
const names = {
  ward: "Вард",
  average: "Средняя связь",
  complete: "Полная связь",
  single: "Одиночная связь",
};
const numeric = ["k", "n_init", "seed", "max_iter", "tol"];
const label = (m) => (m === "km" ? "k-средних" : names[r.config.linkage]);
let defaults,
  r,
  page = "overview",
  axes = "pca",
  busy = false;

function table(head, rows, selected = -1) {
  const row = (cells, tag, i) =>
    `<tr class="${i === selected ? "sel" : ""}">` +
    cells.map((v) => `<${tag}>${v}</${tag}>`).join("") +
    "</tr>";
  return (
    `<div class="scroll"><table><thead>${row(head, "th")}</thead><tbody>` +
    rows.map((values, i) => row(values, "td", i)).join("") +
    "</tbody></table></div>"
  );
}
const card = (title, body) => `<article><h3>${title}</h3>${body}</article>`;
const hint = (text) => `<div class="hint">${text}</div>`;
const grid = (fn) => `<div class="grid">${methods.map(fn).join("")}</div>`;
const stat = (title, value, sub, cls = "") =>
  `<div class="stat"><span>${title}</span><b class="${cls}">${value}</b><small>${sub}</small></div>`;
const svg = (body, title) =>
  `<svg class="chart" viewBox="0 0 430 295" role="img" aria-label="${title}">${body}</svg>`;
const line = (x, y, x2, y2, color = "#e1e9eb", width = 1, style = "") =>
  `<line x1="${x}" y1="${y}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${width}" ${style}/>`;
const text = (x, y, v, anchor = "middle", cls = "") =>
  `<text x="${x}" y="${y}" text-anchor="${anchor}" class="${cls}">${v}</text>`;
const seq = (n) => Array.from({ length: n }, (_, i) => i);
const ticks = (min, max, n) => seq(n + 1).map((i) => min + (i * (max - min)) / n);
const scale = (lo, hi, a, b) => (v) => a + ((v - lo) * (b - a)) / (hi - lo);
const ytitle = (s) =>
  `<g transform="translate(14 135) rotate(-90)">${text(0, 0, s, "middle", "axis")}</g>`;
const hgrid = (values, sy, dec = 1) =>
  values.map((v) => line(58, sy(v), 414, sy(v)) + text(50, sy(v) + 4, num(v, dec), "end")).join("");

function scatter(m) {
  const pc = axes === "pca";
  const [x, y] = pc ? [0, 1] : axes.split("-").map(Number);
  const pts = pc ? r.pca : r.points.map((p) => [p[x + 4], p[y + 4]]);
  const titles = [x, y].map((i) =>
    pc ? `ГК${i + 1} (${num(100 * r.variance[i], 1)} %)` : oxide(r.features[i]) + ", %",
  );
  const bounds = [0, 1].map((i) => {
    const values = pts.map((p) => p[i]);
    return [Math.floor(Math.min(...values) - 0.1), Math.ceil(Math.max(...values) + 0.1)];
  });
  const sx = scale(...bounds[0], 58, 414),
    sy = scale(...bounds[1], 249, 13);
  let body = hgrid(ticks(...bounds[1], 4), sy);
  for (const v of ticks(...bounds[0], 5))
    body += line(sx(v), 13, sx(v), 249) + text(sx(v), 267, num(v, 1));
  body += text(236, 289, titles[0], "middle", "axis") + ytitle(titles[1]);
  body += pts
    .map(
      ([a, b], i) =>
        `<circle data-i="${i}" cx="${sx(a)}" cy="${sy(b)}" r="3.5" fill="${colors[r[m].labels[i] - 1]}" opacity=".77" stroke="white" stroke-width=".55"/>`,
    )
    .join("");
  return card(
    label(m),
    svg(body, "Проекция кластеров, " + label(m)) +
      `<div class="legend">` +
      r[m].sizes.map((n, i) => `<span>${dot(i)}К${i + 1} <b>${n}</b></span>`).join("") +
      "</div>",
  );
}

function silhouettes(m) {
  const result = r[m],
    lo = Math.min(...result.samples) < -0.5 ? -1 : -0.5,
    sx = scale(lo, 1, 58, 414);
  let body = ytitle("Кластеры"),
    y = 12;
  for (const v of ticks(lo, 1, lo === -1 ? 8 : 6))
    body += line(sx(v), 8, sx(v), 254) + text(sx(v), 271, num(v, 2));
  const step = (238 - 5 * (result.sizes.length - 1)) / r.points.length;
  result.sizes.forEach((n, i) => {
    const samples = result.samples.filter((v, j) => result.labels[j] === i + 1).sort((a, b) => b - a);
    body += text(43, y + (n * step) / 2 + 4, i + 1, "end");
    for (const v of samples) {
      body += line(sx(0), y, sx(v), y, colors[i], step + 0.25);
      y += step;
    }
    y += 5;
  });
  const mean = sx(result.silhouette);
  body +=
    line(sx(0), 8, sx(0), 254, "#658593") +
    line(mean, 7, mean, 254, "#142c40", 1.8, 'stroke-dasharray="4 3"');
  return card(
    "Силуэт · " + label(m),
    svg(body + text(236, 292, "s(i)", "middle", "axis"), "Силуэты") +
      `<p>Пунктир — среднее ${num(result.silhouette, 4)}. Значений ниже нуля — ${result.negative}.</p>`,
  );
}

function overview() {
  const cfg = r.config,
    a = r.km,
    b = r.hc,
    percent = 100 * (r.variance[0] + r.variance[1]);
  const metrics = [
    ["Силуэт ↑", "silhouette", 4],
    ["Калинский — Харабас ↑", "ch", 2],
    ["Дэвис — Болдин ↓", "db", 4],
    ["Сумма квадратов (SSE) ↓", "sse", 2],
    ["Отрицательные силуэты ↓", "negative", 0],
  ];
  const options = [
    ["pca", `Главные компоненты · ${num(percent, 1)} %`],
    ["0-1", "Na₂O × CaO"],
    ["2-3", "K₂O × MgO"],
    ["4-5", "Al₂O₃ × SiO₂"],
  ];
  const difference = a.silhouette - b.silhouette;
  const higher = difference > 0 ? label("km") : label("hc");
  const order = `Разница средних силуэтов — <b>${num(Math.abs(difference), 4)}</b>${Math.abs(difference) < 0.00005 ? "" : " в пользу метода «" + higher + "»"}.`;
  const small = Math.min(...a.sizes, ...b.sizes);
  return (
    `<div class="stats">` +
    stat("Силуэт · k-средних", num(a.silhouette, 4), `${r.iterations} ит. в лучшем запуске`, "em") +
    stat("Силуэт · " + label("hc"), num(b.silhouette, 4), `${cfg.k} кл. · евклидова метрика`, "alt") +
    stat("Согласие методов", num(r.ari, 4), "Скорректированный индекс Рэнда") +
    "</div>" +
    `<div class="row controls"><h2>Разбиение образцов</h2><select id="axes" aria-label="Проекция">${options.map(([value, title]) => `<option value="${value}" ${axes === value ? "selected" : ""}>${title}</option>`).join("")}</select></div>` +
    grid(scatter) +
    hint(`<b>k = ${cfg.k}.</b> ${order} ${r.ari > 0.95 ? "Методы дают почти одинаковые разбиения." : "Сопоставьте назначения в таблице на вкладке «Кластеры»."}
    ${small < 5 ? `<b class="warn">Есть очень малая группа (${small}). Проверьте влияние крайних значений.</b>` : ""}
    ${r.iterations >= cfg.max_iter ? '<b class="warn">Достигнут лимит итераций. Проверьте результат с большим лимитом.</b>' : ""}
    Наведите курсор на точку для сравнения двух назначений.`) +
    card(
      "Качество разбиений",
      table(
        ["Показатель", label("km"), label("hc")],
        metrics.map(([s, f, n]) => [s, num(a[f], n), num(b[f], n)]),
      ) +
        "<p>Стрелка показывает желательное направление. Все метрики рассчитаны по полному набору выбранных координат. Проекция меняет только рисунок. Для одиночного объекта силуэт принят равным 0.</p>",
    ) +
    grid(silhouettes)
  );
}

function profiles() {
  const all = (fn) =>
    methods.flatMap((m) =>
      r[m].profiles.map((p, i) => [dot(i) + label(m) + " · К" + (i + 1), ...fn(p)]),
    );
  const id = seq(r.config.k).map((i) => "К" + (i + 1));
  return (
    card(
      "Средний состав групп, %",
      table(
        ["Метод", "n", ...r.features.map(oxide)],
        all((p) => [p.n, ...p.mean.map((v) => num(v, 2))]),
      ) +
        "<p>Группы упорядочены по среднему Na₂O отдельно для каждого метода. Здесь приведены все шесть оксидов, включая выключенные. Одинаковый номер сам по себе не гарантирует совпадения групп.</p>",
    ) +
    card(
      "Совпадение назначений",
      table(
        ["k-средних ↓ / " + label("hc") + " →", ...id],
        r.cross.map((row, i) => [id[i], ...row]),
      ) +
        `<p>ARI = ${num(r.ari, 4)}. Единица означает совпадение с точностью до перестановки меток. Значение около нуля соответствует случайному уровню.</p>`,
    ) +
    card(
      "Образцы у границы",
      table(
        ["№", "Место / код", "Кл. k-ср.", "s · k-ср.", "Кл. иер.", "s · иер.", "Na₂O, %", "CaO, %"],
        seq(r.points.length)
          .sort(
            (i, j) =>
              Math.min(r.km.samples[i], r.hc.samples[i]) - Math.min(r.km.samples[j], r.hc.samples[j]),
          )
          .slice(0, 6)
          .map((i) => {
            const p = r.points[i];
            return [
              p[0],
              p[1] + " / " + p[2],
              r.km.labels[i],
              num(r.km.samples[i]),
              r.hc.labels[i],
              num(r.hc.samples[i]),
              num(p[4], 2),
              num(p[5], 2),
            ];
          }),
      ) +
        "<p>Для каждого сосуда выбран меньший из двух силуэтов. Здесь показаны шесть сосудов с самыми низкими значениями. Отрицательное значение означает, что в среднем объект ближе к соседней группе.</p>",
    ) +
    card(
      "Центры в стандартизованных координатах",
      table(
        ["Группа", ...r.variables.map(oxide)],
        all((p) => p.center.map((v) => num(v))),
      ),
    ) +
    card(
      "Компактность",
      table(
        ["Группа", "Радиус ср.", "Радиус RMS", "Радиус макс.", "Попарное ср.", "Силуэт"],
        all((p) => [p.radius, p.rms, p.max_radius, p.within, p.silhouette].map((v) => num(v))),
      ) +
        "<p>Радиус — расстояние объекта до центра. RMS — среднеквадратический радиус. В группе из одного объекта нет пар.</p>",
    ) +
    card(
      "Межкластерные расстояния",
      table(
        ["Метод", "Пара", "Между центрами", "Попарное ср.", "Минимум"],
        methods.flatMap((m) =>
          r[m].pairs.map((p) => [
            label(m),
            `К${p.a} и К${p.b}`,
            num(p.centers),
            num(p.between),
            num(p.closest),
          ]),
        ),
      ),
    ) +
    card(
      "Значимость признаков · η²",
      table(
        ["Координата", ...methods.map(label)],
        r.variables.map((f, i) => [oxide(f), ...methods.map((m) => num(r[m].eta[i] * 100, 1) + " %")]),
      ) +
        "<p>Доля разброса координаты, связанная с различиями средних групп. При ALR сравниваются логарифмы отношений к SiO₂, при CLR — к геометрическому среднему. Это описание разбиения, а не проверка причинности.</p>",
    ) +
    card(
      "Сопоставление с периодами",
      table(
        ["Группа", "I", "II", "III", "IV"],
        all((p) => p.periods),
      ) +
        table(
          ["Метод", "ARI по периоду", "NMI по периоду"],
          methods.map((m) => [label(m), num(r[m].period_ari, 4), num(r[m].period_nmi, 4)]),
        ) +
        "<p>Сопоставлены 384 однозначных кода периода. Период не участвовал в обучении и не является эталоном состава.</p>",
    )
  );
}

function curve() {
  const all = r.sweep.flatMap((s) => methods.map((m) => s[m].silhouette));
  const lo = Math.floor(Math.min(...all) * 20 - 0.2) / 20,
    hi = Math.ceil(Math.max(...all) * 20 + 0.2) / 20;
  const sx = scale(2, 8, 58, 414),
    sy = scale(lo, hi, 246, 16);
  let body = hgrid(ticks(lo, hi, 5), sy, 2) + ytitle("Средний силуэт");
  for (const { k } of r.sweep) {
    if (k === r.config.k) body += line(sx(k), 8, sx(k), 250, "#a5b6bd", 2, 'stroke-dasharray="4 4"');
    body += text(sx(k), 266, k);
  }
  methods.forEach((m, i) => {
    const pts = r.sweep.map((row) => [sx(row.k), sy(row[m].silhouette)]);
    body += `<polyline points="${pts.join(" ")}" stroke="${colors[i]}" stroke-width="2.5" fill="none"/>`;
    body += pts.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="4" fill="${colors[i]}"/>`).join("");
  });
  return card(
    "Силуэт по числу групп",
    svg(body + text(236, 290, "Число кластеров k", "middle", "axis"), "Изменение силуэта") +
      `<div class="legend">${methods.map((m, i) => `<span>${dot(i)}${label(m)}</span>`).join("")}</div>`,
  );
}

function tree() {
  const { x, y, counts } = r.tree,
    top = Math.max(...y.flat()) * 1.06;
  const sx = scale(0, 120, 58, 414),
    sy = scale(0, top, 246, 12);
  let body = hgrid(ticks(0, top, 5), sy, 1) + ytitle("Высота слияния");
  x.forEach((segment, i) => {
    body += `<polyline points="${segment.map((v, j) => [sx(v), sy(y[i][j])]).join(" ")}" stroke="#28627d" stroke-width="2" fill="none"/>`;
  });
  const heights = y.map((p) => p[1]).sort((a, b) => b - a);
  const cut = sy((heights[r.config.k - 2] + heights[r.config.k - 1]) / 2);
  body += line(58, cut, 414, cut, colors[1], 2, 'stroke-dasharray="4 3"');
  counts.forEach((n, i) => (body += text(sx(i * 10 + 5), 266, n)));
  return card(
    "Дендрограмма · " + label("hc"),
    svg(body + text(236, 290, "Размеры поддеревьев", "middle", "axis"), "Дендрограмма") +
      "<div class='legend'>Пунктир — уровень разреза дерева</div>",
  );
}

function sweep() {
  function best(m, f, sign = 1) {
    return r.sweep.reduce((a, b) => (sign * a[m][f] > sign * b[m][f] ? a : b)).k;
  }
  return (
    `<div class="grid">${curve()}${tree()}</div>` +
    hint(
      methods
        .map(
          (m) =>
            `<b>${label(m)}</b> · максимум силуэта при k = ${best(m, "silhouette")}, максимум CH при k = ${best(m, "ch")}, минимум DB при k = ${best(m, "db", -1)}.`,
        )
        .join("<br>"),
    ) +
    methods
      .map((m) =>
        card(
          label(m),
          table(
            ["k", "Силуэт ↑", "CH ↑", "DB ↓", "s < 0", "Численности"],
            r.sweep.map((row) => [
              row.k,
              num(row[m].silhouette, 4),
              num(row[m].ch, 2),
              num(row[m].db),
              row[m].negative,
              row[m].sizes.join(" / "),
            ]),
            r.config.k - 2,
          ),
        ),
      )
      .join("") +
    hint(
      "Каждый расчёт проверяет k от 2 до 8 с теми же настройками. При близких оценках проверьте размер самой маленькой группы и объяснимость её состава.",
    )
  );
}

function dataPage() {
  const explanation = {
    alr: "ALR: ln(x / SiO₂). Каждую выбранную долю, кроме SiO₂, делим на долю SiO₂ в том же сосуде и берём натуральный логарифм.",
    clr: "CLR: ln(x / g), где g — геометрическое среднее выбранных частей одного образца.",
    raw: "Использованы исходные процентные содержания оксидов.",
  };
  const stats = (rows) =>
    table(
      [
        "Признак",
        "n",
        "Нули",
        "Среднее",
        "Ст. откл.",
        "Мин.",
        "Q₁",
        "Медиана",
        "Q₃",
        "Макс.",
        "За IQR¹",
        "W",
        "p",
      ],
      rows.map((s) => [
        oxide(s.name),
        s.n,
        s.zeros,
        ...[s.mean, s.sd, s.minimum, s.q1, s.median, s.q3, s.maximum].map((v) => num(v, 2)),
        s.outliers,
        num(s.w),
        s.p.toExponential(2).replace(".", ","),
      ]),
    );
  return (
    card(
      "Французское стекло · folio / verre",
      "<p>398 сосудов из 15 мест. Данные электронно-зондового микроанализа J. Barrera и B. Velde (1989). Из десяти компонентов выбраны шесть без нулей и пропусков. Место, тип, цвет и датировка не входят в расстояние.</p>",
    ) +
    card(
      "Исходный состав, %",
      stats(r.stats) +
        "<p>¹ Число значений вне [Q₁ − 1,5 IQR, Q₃ + 1,5 IQR]. W и p относятся к критерию Шапиро — Уилка. Статистики рассчитаны без пропусков.</p>",
    ) +
    hint(
      explanation[r.config.transform] +
        " Затем каждая координата стандартизуется по среднему и стандартному отклонению с делителем n.",
    ) +
    card("Перед стандартизацией", stats(r.transformed)) +
    card(
      "Корреляции Пирсона",
      table(
        ["Координата", ...r.variables.map(oxide)],
        r.corr.map((row, i) => [oxide(r.variables[i]), ...row.map((v) => num(v, 2))]),
      ),
    )
  );
}

function render() {
  $("tip").hidden = true;
  $("view").innerHTML = { overview, profiles, sweep, data: dataPage }[page]();
  if ($("axes"))
    $("axes").onchange = (e) => {
      axes = e.target.value;
      render();
    };
}
$("view").addEventListener("pointerover", (e) => {
  if (e.target.dataset.i === undefined) return;
  const i = Number(e.target.dataset.i),
    p = r.points[i],
    t = $("tip");
  document.querySelectorAll(`[data-i="${i}"]`).forEach((el) => el.classList.add("hot"));
  t.textContent =
    `№ ${p[0]} · ${p[1]} / ${p[2]} · период ${p[3]}\nNa₂O ${num(p[4], 2)} %  ·  CaO ${num(p[5], 2)} %\n` +
    methods.map((m) => `${label(m)}: К${r[m].labels[i]}, s = ${num(r[m].samples[i])}`).join("\n");
  t.hidden = false;
  t.style.left = Math.min(e.clientX + 14, innerWidth - t.offsetWidth - 8) + "px";
  t.style.top = Math.max(4, e.clientY - t.offsetHeight - 10) + "px";
});
$("view").addEventListener("pointerout", (e) => {
  if (e.target.dataset.i === undefined) return;
  $("tip").hidden = true;
  document.querySelectorAll(".hot").forEach((el) => el.classList.remove("hot"));
});
document.querySelectorAll("nav button").forEach(
  (button) =>
    (button.onclick = () => {
      if (!r) return;
      document.querySelector("nav .active").classList.remove("active");
      button.classList.add("active");
      page = button.dataset.page;
      render();
    }),
);

function updateForm() {
  $("kval").value = $("k").value;
  const base = $("SiO2");
  base.disabled = $("transform").value === "alr";
  if (base.disabled) base.checked = true;
}
function params() {
  const cfg = {};
  for (const key of numeric) cfg[key] = Number($(key).value);
  for (const key of ["init", "linkage", "transform"]) cfg[key] = $(key).value;
  cfg.features = [...document.querySelectorAll("#features input:checked")].map((el) => el.id);
  return cfg;
}
function changeStatus(message, error = false) {
  $("status").textContent = message;
  $("status").classList.toggle("error", error);
}
function dirty() {
  updateForm();
  changeStatus("Настройки изменены. Нажмите «Пересчитать».", true);
}
async function run() {
  if (busy) return;
  const cfg = params();
  busy = true;
  $("run").disabled = $("reset").disabled = true;
  changeStatus("Считаю для k от 2 до 8…");
  try {
    const response = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(cfg),
    });
    const data = await response.json();
    if (!response.ok) throw Error(data.error);
    r = data;
    render();
    $("download").disabled = $("json").disabled = false;
    if (JSON.stringify(params()) !== JSON.stringify(cfg)) dirty();
    else
      changeStatus(
        `Готово · k = ${cfg.k} · ${cfg.transform.toUpperCase()} · ${r.variables.length} коорд.`,
      );
  } catch (e) {
    changeStatus(e.message + " Расчёт не обновлён.", true);
  } finally {
    busy = false;
    $("run").disabled = $("reset").disabled = false;
  }
}
function reset() {
  axes = "pca";
  for (const key in defaults) if (key !== "features") $(key).value = defaults[key];
  for (const el of document.querySelectorAll("#features input"))
    el.checked = defaults.features.includes(el.id);
  updateForm();
  run();
}
$("form").oninput = dirty;
$("form").onsubmit = (e) => {
  e.preventDefault();
  run();
};
$("ticks").innerHTML = seq(7)
  .map((i) => `<button type="button">${i + 2}</button>`)
  .join("");
$("ticks").onclick = (e) => {
  if (e.target.tagName === "BUTTON") {
    $("k").value = e.target.textContent;
    dirty();
  }
};
$("features").innerHTML = ["Na2O", "CaO", "K2O", "MgO", "Al2O3", "SiO2"]
  .map((f) => `<label><input id="${f}" type="checkbox">${oxide(f)}</label>`)
  .join("");
function saveFile(name, type, content) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([content], { type }));
  a.download = `verre-${r.config.transform}-k${r.config.k}-${name}`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}
$("download").onclick = () => {
  const head = ["id", "Site", "Sample", "Periode", ...r.features, "kmeans", "hierarchy", "s_km", "s_hc"];
  const rows = r.points.map((p, i) => [
    ...p,
    r.km.labels[i],
    r.hc.labels[i],
    r.km.samples[i],
    r.hc.samples[i],
  ]);
  saveFile(
    "clusters.csv",
    "text/csv;charset=utf-8",
    "\uFEFF" +
      [head, ...rows]
        .map((row) =>
          row.map((v) => (typeof v === "number" ? String(v).replace(".", ",") : v)).join(";"),
        )
        .join("\r\n"),
  );
};
$("json").onclick = () => saveFile("analysis.json", "application/json", JSON.stringify(r, null, 2));
fetch("/config")
  .then((res) => res.json())
  .then((cfg) => {
    defaults = cfg;
    $("reset").onclick = reset;
    reset();
  })
  .catch(() => changeStatus("Не удалось загрузить параметры. Проверьте сервер.", true));
