"use strict";

const yen = new Intl.NumberFormat("ja-JP");
const signed = new Intl.NumberFormat("ja-JP", { signDisplay: "exceptZero" });
const svgNamespace = "http://www.w3.org/2000/svg";

function svgNode(name, attributes, text) {
  const element = document.createElementNS(svgNamespace, name);
  for (const [attribute, value] of Object.entries(attributes)) {
    element.setAttribute(attribute, value);
  }
  if (text !== undefined) element.textContent = text;
  return element;
}

function mountChart(figure, data) {
  const svg = figure.querySelector("svg");
  const slider = figure.querySelector("input");
  const readout = figure.querySelector("output");
  const detail = figure.querySelector('[data-range="detail"]');
  const full = figure.querySelector('[data-range="full"]');
  const recovery = figure.querySelector("[data-recovery]");
  const [before, after, recovered] = data.indices;
  let end = data.detail_end;
  let selected = after;
  let geometry;
  let cursor;
  let activePoint;

  function select(index) {
    selected = Math.min(Math.max(index, 0), end);
    slider.value = selected;
    const change = data.changes[selected];
    const salary = data.start + selected;
    readout.textContent = "給与 " + yen.format(salary) + "円 / 部分手取り " +
      yen.format(data.baseline + change) + "円（直前比 " + signed.format(change) + "円）";
    slider.setAttribute("aria-valuetext", yen.format(salary) + "円");
    const { x, y } = geometry;
    cursor.setAttribute("x1", x(selected));
    cursor.setAttribute("x2", x(selected));
    activePoint.setAttribute("cx", x(selected));
    activePoint.setAttribute("cy", y(change));
  }

  function draw() {
    const width = Math.round(svg.clientWidth);
    const height = svg.clientHeight;
    if (!width || !height) return;
    const left = 52, right = width - 20, top = 13, bottom = height - 30;
    const changes = data.changes.slice(0, end + 1);
    const minimum = Math.min(...changes);
    const maximum = Math.max(...changes);
    const padding = Math.max(2, Math.ceil((maximum - minimum) * 0.1));
    const low = minimum - padding;
    const high = maximum + padding;
    const x = (index) => left + (right - left) * index / end;
    const y = (change) => bottom - (bottom - top) * (change - low) / (high - low);
    geometry = { x, y };
    svg.setAttribute("viewBox", [0, 0, width, height].join(" "));

    const marks = [];
    for (const tick of new Set([minimum, 0, maximum])) {
      const position = y(tick);
      marks.push(svgNode("line", { x1: left, x2: right, y1: position, y2: position,
        class: tick === 0 ? "chart-reference" : "chart-grid" }));
      // Always label zero. A nearby extreme would overlap its label.
      if (tick === 0 || Math.abs(position - y(0)) > 18) {
        marks.push(svgNode("text", { x: left - 6, y: position + 4, "text-anchor": "end" },
          signed.format(tick)));
      }
    }
    const divisions = width > 510 ? 5 : 3;
    for (let division = 0; division <= divisions; division++) {
      const index = Math.round(end * division / divisions);
      marks.push(svgNode("text", { x: x(index), y: bottom + 20,
        "text-anchor": division === divisions ? "end" : division === 0 ? "start" : "middle" },
        signed.format(index - before)));
    }
    const points = changes.map((change, index) => x(index).toFixed(2) + "," + y(change).toFixed(2));
    marks.push(svgNode("polyline", { points: points.join(" "), class: "chart-line" }));
    marks.push(svgNode("line", { x1: x(before), x2: x(after), y1: y(0), y2: y(changes[after]),
      class: "chart-boundary" }));
    for (const index of [before, after, recovered]) {
      if (index === null || index > end) continue;
      marks.push(svgNode("circle", { cx: x(index), cy: y(changes[index]), r: 4,
        class: index === after ? "chart-point after" : "chart-point" }));
    }
    cursor = svgNode("line", { y1: top, y2: bottom, class: "chart-cursor" });
    activePoint = svgNode("circle", { r: 5, class: "chart-point selected" });
    svg.replaceChildren(...marks, cursor, activePoint);
    slider.max = end;
    select(selected);
  }

  function setRange(showFull) {
    end = showFull ? data.changes.length - 1 : data.detail_end;
    full.setAttribute("aria-pressed", showFull);
    detail.setAttribute("aria-pressed", !showFull);
    draw();
  }

  detail.addEventListener("click", () => setRange(false));
  full.addEventListener("click", () => setRange(true));
  slider.addEventListener("input", () => select(slider.valueAsNumber));
  figure.querySelector("[data-boundary]").addEventListener("click", () => select(after));
  if (recovery) recovery.addEventListener("click", () => select(recovered));
  svg.addEventListener("pointerdown", (event) => {
    const { x } = geometry;
    const local = event.clientX - svg.getBoundingClientRect().left;
    select(Math.round(end * (local - x(0)) / (x(end) - x(0))));
  });
  figure.hidden = false;
  draw();
  new ResizeObserver(draw).observe(svg);
}

const chartData = JSON.parse(document.getElementById("chart-data").textContent);
for (const figure of document.querySelectorAll("[data-chart]")) {
  mountChart(figure, chartData[figure.dataset.chart]);
}

// The Lean-generated table records every gross salary at which a value changes.
function stepValue(points, gross) {
  let low = 0;
  let high = points.length;
  while (high - low > 1) {
    const middle = Math.floor((low + high) / 2);
    if (points[middle][0] <= gross) low = middle;
    else high = middle;
  }
  return points[low][1];
}

function firstSalary(start, count, predicate) {
  for (let gross = start; gross < start + count; gross++) {
    if (predicate(gross)) return gross;
  }
  return null;
}

function mountScenarioExplorer(form, data) {
  const { property, partnerGross, partnerStandard, partnerCare, claimantGross, claimantCare, claim, child } = form.elements;
  const claimant = form.querySelector("[data-claimant]");
  const result = document.getElementById("scenario-result");
  const values = document.getElementById("scenario-values");
  const lookup = data.salary_lookup;
  const salaryRange = yen.format(lookup.minimum) + "〜" + yen.format(lookup.maximum) + "円";
  const currency = (value) => yen.format(value) + "円";
  let currentProperty;
  partnerGross.min = lookup.minimum;
  partnerGross.max = lookup.maximum;
  document.getElementById("scenario-salary-range").textContent = "入力範囲 " + salaryRange;

  const profiles = new Map(data.P003.map((row) => [row.claimant_gross, row.claimant_standard]));
  claimantGross.replaceChildren(...Array.from(profiles, ([gross, standard]) =>
    new Option(currency(gross) + " ／ " + currency(standard), gross)));

  function appendValue(label, value) {
    const block = document.createElement("div");
    const heading = document.createElement("dt");
    const amount = document.createElement("dd");
    heading.textContent = label;
    amount.textContent = value;
    block.append(heading, amount);
    values.append(block);
  }

  function update() {
    const cases = data[property.value];
    const household = property.value === "P003";
    if (currentProperty !== property.value) {
      const grades = new Set(cases.map((row) => row.partner_standard));
      partnerStandard.replaceChildren(...Array.from(grades, (grade) => new Option(currency(grade), grade)));
      if (!currentProperty || partnerGross.valueAsNumber === data[currentProperty][0].gross_before) {
        partnerGross.value = cases[0].gross_before;
      }
      currentProperty = property.value;
    }
    claimant.hidden = !household;
    claimant.disabled = !household;
    const gross = partnerGross.valueAsNumber;
    partnerGross.setAttribute("aria-invalid", String(!partnerGross.validity.valid));
    values.replaceChildren();
    if (!partnerGross.validity.valid) {
      result.textContent = salaryRange + "の整数を入力してください。";
      result.classList.remove("has-drop");
      values.hidden = true;
      return;
    }
    values.hidden = false;
    const partnerTable = lookup.partner.find((row) => row.standard === Number(partnerStandard.value) &&
      String(row.care) === partnerCare.value);
    const claimantTable = household ? lookup.claimant.find((row) => row.gross === Number(claimantGross.value) &&
      String(row.care) === claimantCare.value) : null;
    const childTable = household ? claimantTable.children[child.value] : null;
    const spouseAllowanceAt = (salary) => claim.value === "true" ? stepValue(lookup.spouse_steps, salary) : 0;
    const netAt = (salary) => {
      const partnerNet = salary - stepValue(partnerTable.burden_steps, salary);
      return household ? partnerNet + childTable.partial[spouseAllowanceAt(salary)] : partnerNet;
    };
    const before = netAt(gross);
    const after = netAt(gross + 1);
    const change = after - before;
    const drop = change < 0;
    result.textContent = "配偶者給与 " + yen.format(gross) + " → " +
      currency(gross + 1) + "。部分手取り " + signed.format(change) + "円。";
    result.classList.toggle("has-drop", drop);

    appendValue("部分手取りの前後", yen.format(before) + " → " + currency(after));
    appendValue("配偶者が給与から支払う年間保険料", currency(partnerTable.premium));
    if (household) {
      appendValue("本人が給与から支払う年間保険料", currency(claimantTable.premium));
      appendValue("配偶者控除・配偶者特別控除の前後",
        yen.format(spouseAllowanceAt(gross)) + " → " + currency(spouseAllowanceAt(gross + 1)));
      appendValue("子どもの所得税の扶養控除", currency(childTable.deduction));
    }
    if (drop) {
      const recovered = firstSalary(gross + 2, data.recovery_limit, (salary) => netAt(salary) >= before);
      appendValue("元の水準に回復する配偶者給与", recovered === null
        ? "増収後 +" + currency(data.recovery_limit) + "までに未確認"
        : currency(recovered));
    } else if (!household) {
      const nearby = firstSalary(gross + 1, 1000, (salary) => netAt(salary) < netAt(salary - 1));
      appendValue("比較点から1,000円以内の最初の減少", nearby === null
        ? "範囲内では減少なし"
        : "配偶者給与 " + currency(nearby));
    }
  }

  form.addEventListener("change", update);
  partnerGross.addEventListener("input", update);
  form.addEventListener("submit", (event) => event.preventDefault());
  update();
  for (const element of [form, result]) element.hidden = false;
}

const scenarioForm = document.getElementById("scenario-controls");
const scenarioData = JSON.parse(document.getElementById("scenario-data").textContent);
mountScenarioExplorer(scenarioForm, scenarioData);
