"""Render the public dashboard and README summary from checked-in findings."""
import argparse
import csv
import hashlib
import json
import re
from html import escape
from itertools import groupby
from string import Template

from sources import ROOT

REPO = "https://github.com/kousukekikuchi1984/japan-fiscal-verification"
BLOB = REPO + "/blob/main"
PAGES = "https://kousukekikuchi1984.github.io/japan-fiscal-verification/"
BEGIN = "<!-- dashboard-summary:start -->"
END = "<!-- dashboard-summary:end -->"
TITLES = {
    "P001": "配偶者個人の単調性",
    "P003": "世帯の単調性",
    "TAX-ROUNDING": "同じ千円区分内で算出所得税額が等しい",
    "T001": "標準報酬の随時改定は7月に反映",
    "T002": "加入対象の雇用と被扶養者認定の排他性",
}
STATUS = {
    "REFUTED": ("反例あり", "refuted"),
    "PROVEN": ("証明済み", "proven"),
    "BOUNDED_PASS": ("有限探索で違反0", "bounded"),
    "measured": ("測定済み", "measured"),
    "UNKNOWN": ("未検証", "unknown"),
}
QUANTITIES = {"individual_partial": "配偶者個人", "household_partial": "夫婦世帯"}
SCOPE = "東京都・協会けんぽ東京支部、夫婦35歳、本人給与600万円。算出所得税段階の部分手取り。"


def load(path):
    return json.loads((ROOT / path).read_text())


def badge(status):
    label, style = STATUS[status]
    return f'<span class="badge badge-{style}">{label}</span>'


def jp_yen(value):
    return f"{value:,}円"


def ratio(numerator, denominator):
    if numerator % denominator == 0:
        return f"{numerator // denominator:,}倍"
    return f"{numerator:,} / {denominator:,}倍"


def source_line(path, pattern):
    for line_number, line in enumerate((ROOT / path).read_text().splitlines(), 1):
        if line.startswith(pattern):
            return f"{BLOB}/{path}#L{line_number}"
    raise ValueError(f"{path}: missing declaration {pattern}")


def anchor(row):
    return row["property_id"].lower()


def references(row):
    sources = "".join(f'<a href="{BLOB}/{escape(path)}">{escape(path.rsplit("/", 1)[-1])} ↗</a>'
                      for path in row["source_references"])
    assumptions = "".join(f"<li>{escape(item)}</li>" for item in row["assumptions"])
    return f"<ul>{assumptions}</ul>", sources


def series_data(row, windows):
    before, after = row["before"], row["after"]
    recovery = row["recovery_gross"]
    window, = [part for part in windows if part[0]["partner_gross"] <= before["gross"]
               <= part[-1]["partner_gross"]]
    start = window[0]["partner_gross"]
    baseline = before["partial"]
    changes = [point[row["quantity"]] - baseline for point in window]
    before_index = before["gross"] - start
    after_index = after["gross"] - start
    recovered_index = None if recovery is None else recovery - start
    if (changes[before_index] != 0 or changes[after_index] != -row["drop"]
            or baseline + changes[after_index] != after["partial"]):
        raise ValueError(f"{row['property_id']}: JSON and CSV disagree")
    first_recovered = next((i for i in range(after_index, len(changes)) if changes[i] >= 0), None)
    if first_recovered != recovered_index:
        raise ValueError(f"{row['property_id']}: inconsistent recovery point")
    detail_end = len(changes) - 1
    if recovered_index is not None:
        context = max(8, (recovered_index - after_index) // 8)
        detail_end = min(detail_end, recovered_index + context)
    return dict(start=start, baseline=baseline, changes=changes, detail_end=detail_end,
                indices=[before_index, after_index, recovered_index])


def render_witness(row):
    assumptions, sources = references(row)
    recovery = row["recovery_gross"]
    template = Template((ROOT / "tools/dashboard/witness.html").read_text())
    return template.substitute(
        id=anchor(row), title=TITLES[row["property_id"]], property=row["property_id"],
        badge=badge(row["status"]), cause=escape(row["cause"]), drop=f"{row['drop']:,}",
        gross_before=f"{row['before']['gross']:,}", gross_after=f"{row['after']['gross']:,}",
        partial_before=f"{row['before']['partial']:,}", partial_after=f"{row['after']['partial']:,}",
        recovery=jp_yen(recovery) if recovery is not None else "観測範囲内で回復未確認",
        recovery_button='<button type="button" data-recovery>回復点</button>' if recovery is not None else "",
        slider_id=anchor(row) + "-salary", artifact=escape(row["artifact"]),
        model_link=source_line("Fiscal.lean", "theorem " + row["artifact"].split(".")[-1] + " "),
        blob=BLOB, assumptions=assumptions, sources=sources,
    )


def render_evidence(row):
    property_id = row["property_id"]
    assumptions, sources = references(row)
    if row["engine"] == "Lean":
        proof_link = source_line("Fiscal.lean", "theorem " + row["artifact"].split(".")[-1] + " ")
        description = f"{row['statement']}。依存公理 {len(row['axioms'])} 件。"
        model_label, result = row["artifact"], "proof"
    else:
        module = {"T001": "Revision", "T002": "Employment"}[property_id]
        proof_link = source_line(row["artifact"], "veil module " + module)
        description = f"初期状態から {row['states']} 状態を探索。"
        model_label, result = module, "temporal"
    return f"""
      <article id="{anchor(row)}">
        <div class="card-heading"><span class="property-id">{property_id}</span>{badge(row['status'])}</div>
        <h3>{TITLES[property_id]}</h3>
        <p class="body-copy">{escape(description)}</p>
        <div class="links"><a href="{proof_link}">{escape(model_label)} ↗</a>
        <a href="{BLOB}/findings/{result}.json">検証JSON ↗</a></div>
        <details><summary>前提条件と出典</summary>{assumptions}<div class="links">{sources}</div></details>
      </article>"""


def render_index(year, snapshot, rows, evidence, observatory, chart_data):
    scenarios = load("findings/scenarios.json")
    for row in rows:
        # Lean emits the original premises first for each property.
        baseline = scenarios[row["property_id"]][0]
        if (baseline["gross_before"], baseline["before"], baseline["after"], baseline["recovery_gross"]) != (
            row["before"]["gross"], row["before"]["partial"], row["after"]["partial"], row["recovery_gross"]
        ):
            raise ValueError(f"{row['property_id']}: scenario baseline disagrees with the Lean witness")
    metrics = []
    for href, label, count, unit, description in [
        ("witness-title", "Leanの単調性反例", len(rows), "件", "P001・P003"),
        ("evidence", "Veilの有限状態探索", len(evidence) - 1, "モデル", "各探索で違反0件"),
        ("p002", "給与の観測点", observatory["measured_points"], "点", "局所区間・1円刻み"),
    ]:
        metrics.append(f"""
          <a class="metric" href="#{href}"><span class="metric-label">{label}</span>
          <span class="metric-value">{count:,}<small>{unit}</small></span>
          <span class="metric-detail">{description}</span></a>""")
    properties = []
    for prop in load("ir/properties.json"):
        property_id = prop["id"]
        status = observatory["properties"][property_id]
        name = f'<a href="#{property_id.lower()}">{property_id}</a>' if status != "UNKNOWN" else property_id
        properties.append(f'<tr><th scope="row">{name}</th><td>{escape(prop["scope"])}</td>'
                          f'<td>{badge(status)}</td></tr>')
    drops = []
    witnesses = {(row["after"]["gross"], row["quantity"]): anchor(row) for row in rows}
    for drop in observatory["drops"]:
        gross, quantity = drop["gross"], drop["quantity"]
        href = witnesses.get((gross, quantity))
        salary = jp_yen(gross)
        if href:
            salary = f'<a href="#{href}">{salary}</a>'
        burden = ratio(drop["marginal_burden_numerator"], drop["delta_gross"])
        drops.append(f'<tr><td>{salary}</td><td>{QUANTITIES[quantity]}</td>'
                     f'<td>{jp_yen(drop["drop"])}</td><td>{burden}</td></tr>')
    template = Template((ROOT / "tools/dashboard/index.html").read_text())
    return template.substitute(
        repo=REPO, blob=BLOB, year_label=f"{year}年分（令和{year - 2018}年分）",
        css_version=hashlib.sha256((ROOT / "docs/dashboard.css").read_bytes()).hexdigest()[:12],
        js_version=hashlib.sha256((ROOT / "docs/dashboard.js").read_bytes()).hexdigest()[:12],
        snapshot=escape(snapshot), metrics="".join(metrics), scope=SCOPE,
        witness_nav="".join(f'<a href="#{anchor(row)}">{row["property_id"]} {QUANTITIES[row["quantity"]]}</a>'
                            for row in rows),
        witnesses="\n".join(map(render_witness, rows)), evidence="".join(map(render_evidence, evidence)),
        properties="\n".join(properties), drops="\n".join(drops),
        chart_data=json.dumps(chart_data, separators=(",", ":")),
        scenario_data=json.dumps(
            dict(scenarios, salary_lookup=load("findings/salary-lookup.json")), separators=(",", ":")
        ),
    )


def render_preview(year, rows, chart_data):
    """Use two separately scaled plots with a zero line and highlighted one-yen step."""
    panels = []
    for index, row in enumerate(rows):
        data = chart_data[anchor(row)]
        changes = data["changes"][:data["detail_end"] + 1]
        before, after, _ = data["indices"]
        origin = 26 + index * 459
        low, high = min(changes), max(changes)
        span = max(1, high - low)

        def x(point):
            return 20 + 380 * point / data["detail_end"]

        def y(change):
            return 171 - 86 * (change - low) / span

        # Preserve turning points and omit exactly collinear observations.
        bends = [0] + [i for i in range(1, len(changes) - 1)
                       if changes[i] - changes[i - 1] != changes[i + 1] - changes[i]]
        bends.append(len(changes) - 1)
        points = " ".join(f"{x(i):.2f},{y(changes[i]):.2f}" for i in bends)
        panels.append(f"""
  <g transform="translate({origin},73)">
    <rect width="420" height="213" rx="10" fill="#fff" stroke="#d8e2de"/>
    <text x="20" y="32" font-size="16" font-weight="700">{row['property_id']} · {QUANTITIES[row['quantity']]}</text>
    <text x="20" y="60" font-size="23" font-weight="750" fill="#9f4230">−{jp_yen(row['drop'])}</text>
    <line x1="20" x2="400" y1="{y(0):.2f}" y2="{y(0):.2f}" stroke="#728e87" stroke-dasharray="4 4"/>
    <polyline points="{points}" stroke="#0a6157" fill="none" stroke-width="2.3"/>
    <line x1="{x(before):.2f}" x2="{x(after):.2f}" y1="{y(0):.2f}" y2="{y(changes[after]):.2f}" stroke="#9f4230" stroke-width="3"/>
    <text x="20" y="195" font-size="14" fill="#4c6260">配偶者給与 {row['before']['gross']:,} → {jp_yen(row['after']['gross'])}</text>
  </g>""")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="930" height="324" viewBox="0 0 930 324" role="img" aria-labelledby="title desc">
  <title id="title">{year}年分の制度検証 · 部分手取りの段差</title>
  <desc id="desc">各図は境界直前の部分手取りをゼロとし、1円の増収時の落差と、その後の変化を別々の尺度で示す。</desc>
  <rect width="930" height="324" rx="14" fill="#f4f6f4"/>
  <g font-family="Inter, Noto Sans CJK JP, system-ui, sans-serif" fill="#172827">
    <text x="26" y="45" font-size="24" font-weight="750">{year}年分 · 給与を1円増やしたときの部分手取り</text>
    {''.join(panels).lstrip()}
    <text x="26" y="308" font-size="13" fill="#4c6260">破線は境界直前の部分手取り。左右の縦軸の尺度は異なります。</text>
  </g>
</svg>
"""


def render_markdown(year, snapshot, rows, evidence, observatory):
    """A public fallback that GitHub renders with the same stable claim anchors."""
    parts = [
        "# 制度検証ダッシュボード", "",
        f"{year}年分（令和{year - 2018}年分） · 法令参照日 {snapshot}", "",
        SCOPE, "",
        f"[前提を変えて比較する]({PAGES}#scenarios) · [比較結果JSON](../findings/scenarios.json)", "",
        "![各反例の前後と回復に向かう部分手取りの変化](dashboard-preview.svg)", "",
        f"単調性の反例 **{len(rows)}件** · 給与の観測点 **{observatory['measured_points']:,}点** · "
        f"Veilの有限探索 **{len(evidence) - 1}モデル**", "",
        "[P001 個人](#p001) · [P003 世帯](#p003) · [P002・P004 限界負担と段差](#p002) · "
        "[検証一覧](#検証一覧) · [証明と探索](#証明と探索)", "",
    ]
    for row in rows:
        property_id = row["property_id"]
        before, after = row["before"], row["after"]
        recovery = row["recovery_gross"]
        model = source_line("Fiscal.lean", "theorem " + row["artifact"].split(".")[-1] + " ")
        parts.extend([
            f"## {property_id}", "",
            f"**{TITLES[property_id]} · {STATUS[row['status']][0]}**", "",
            row["cause"] + "。", "",
            "| 境界の位置 | 配偶者給与 | 部分手取り |", "|---|---:|---:|",
            f"| 直前 | {jp_yen(before['gross'])} | {jp_yen(before['partial'])} |",
            f"| 直後 | {jp_yen(after['gross'])} | {jp_yen(after['partial'])} |", "",
            f"部分手取りの減少 **{jp_yen(row['drop'])}**。回復する給与は "
            + (f"**{jp_yen(recovery)}**。" if recovery is not None else "観測範囲内で未確認。"),
            "", f"[{row['artifact']}]({model}) · [反例JSON](../findings/static.json) · "
            "[出典台帳](../sources/catalog.json)", "",
            "<details>", "<summary>前提条件と出典</summary>", "",
            *[f"- {item}" for item in row["assumptions"]],
            "", " · ".join(f"[{path.rsplit('/', 1)[-1]}](../{path})"
                            for path in row["source_references"]),
            "", "</details>", "",
        ])
    parts.extend(["## 検証一覧", "",
                  "| 命題 | 対象 | 状態 |", "|---|---|---|"])
    for prop in load("ir/properties.json"):
        property_id = prop["id"]
        status = observatory["properties"][property_id]
        label = f"[{property_id}](#{property_id.lower()})" if status != "UNKNOWN" else property_id
        parts.append(f"| {label} | {prop['scope']} | {STATUS[status][0]} |")
    maximum = observatory["observed_maximum_burden"]
    parts.extend(["", "## P002", "",
                  "1円の増収に対する限界負担。観測区間での負担増の最大値は "
                  + f"1円あたり {ratio(maximum['numerator'], maximum['denominator'])}。", "",
                  "## P004", "",
                  "給与を1円増やすと部分手取りが下がる観測点。同じ探索区間の隣接点を比較。", "",
                  "| 配偶者給与 | 評価対象 | 部分手取りの減少 | 負担増 ÷ 1円 |", "|---:|---|---:|---:|"])
    for drop in observatory["drops"]:
        burden = ratio(drop["marginal_burden_numerator"], drop["delta_gross"])
        parts.append(f"| {jp_yen(drop['gross'])} | {QUANTITIES[drop['quantity']]} | "
                     f"{jp_yen(drop['drop'])} | {burden} |")
    parts.extend(["", "[全観測データ](../findings/curve.csv) · [観測指標JSON](../findings/observatory.json)",
                  "", "## 証明と探索", ""])
    for row in evidence:
        parts.extend([f"### {row['property_id']}", "",
                      f"**{TITLES[row['property_id']]} · {STATUS[row['status']][0]}**", ""])
        if row["engine"] == "Lean":
            model = source_line("Fiscal.lean", "theorem " + row["artifact"].split(".")[-1] + " ")
            parts.extend([f"{row['statement']}。依存公理 {len(row['axioms'])} 件。", "",
                          f"[{row['artifact']}]({model}) · [証明JSON](../findings/proof.json)", ""])
        else:
            module = {"T001": "Revision", "T002": "Employment"}[row["property_id"]]
            model = source_line(row["artifact"], "veil module " + module)
            parts.extend([f"初期状態から {row['states']} 状態を探索。", "",
                          f"[{module}]({model}) · [探索JSON](../findings/temporal.json)", ""])
        parts.extend([*[f"- {assumption}" for assumption in row["assumptions"]], ""])
    parts.extend(["制度解釈はレビュー待ち。", "",
                  "[判定方法](methodology.md) · [READMEに戻る](../README.md)", ""])
    return "\n".join(parts)


def render_readme(rows, evidence):
    lines = [
        "## 制度検証ダッシュボード", "",
        f"[![給与を1円増やしたときの部分手取りの段差。タップすると操作版を開きます。](docs/dashboard-preview.svg)]({PAGES})",
        "", f"[操作版を開く]({PAGES}) · [前提を変えて比較]({PAGES}#scenarios) · [GitHubで読む](docs/dashboard.md)", "",
        "| 主張 | 検証結果 | 根拠 |", "|---|---|---|",
    ]
    for row in sorted(rows, key=anchor):
        label = row["property_id"] + " " + TITLES[row["property_id"]]
        result = f"給与 {row['before']['gross']:,} → {jp_yen(row['after']['gross'])}、部分手取り −{jp_yen(row['drop'])}"
        model = source_line("Fiscal.lean", "theorem " + row["artifact"].split(".")[-1] + " ")
        lines.append(f"| [{label}]({PAGES}#{anchor(row)}) | {result} | "
                     f"[Lean反例]({model}) · [JSON](findings/static.json) |")
    for row in evidence:
        property_id = row["property_id"]
        result = "Leanで証明済み" if row["engine"] == "Lean" else f"Veilで到達{row['states']}状態を探索、違反0件"
        json_name = "proof" if row["engine"] == "Lean" else "temporal"
        lines.append(f"| [{TITLES[property_id]}]({PAGES}#{anchor(row)}) | {result} | [検証JSON](findings/{json_name}.json) |")
    lines.extend(["", SCOPE + "住民税・復興特別所得税・給付・最終納付額の丸めは対象外。", "",
                  f"[P002 限界負担]({PAGES}#p002) · [P004 段差]({PAGES}#p004) · [P001〜P007の検証状態]({PAGES}#properties)",
                  ""])
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if a generated file differs")
    check = parser.parse_args().check
    rows = sorted(load("findings/static.json"), key=anchor, reverse=True)
    evidence = [load("findings/proof.json"), *load("findings/temporal.json")]
    observatory = load("findings/observatory.json")
    year, = {row["income_year"] for row in rows}
    snapshot, = {row["legal_snapshot"] for row in [*rows, *evidence]}
    with (ROOT / "findings/curve.csv").open() as stream:
        curve = [{key: int(value) for key, value in row.items()} for row in csv.DictReader(stream)]
    windows = [list(point for _, point in group) for _, group in
               groupby(enumerate(curve), key=lambda pair: pair[1]["partner_gross"] - pair[0])]
    chart_data = {anchor(row): series_data(row, windows) for row in rows}
    readme = (ROOT / "README.md").read_text()
    replacement = BEGIN + "\n\n" + render_readme(rows, evidence) + "\n" + END
    readme, count = re.subn(re.escape(BEGIN) + ".*?" + re.escape(END),
                          lambda _: replacement, readme, flags=re.S)
    if count != 1:
        raise ValueError("README must contain exactly one dashboard summary block")
    for path, content in {
        "docs/dashboard.md": render_markdown(year, snapshot, rows, evidence, observatory),
        "docs/index.html": render_index(year, snapshot, rows, evidence, observatory, chart_data),
        "docs/dashboard-preview.svg": render_preview(year, rows, chart_data),
        "README.md": readme,
    }.items():
        output = ROOT / path
        if check:
            if not output.exists() or output.read_text() != content:
                raise SystemExit(f"{path} is stale. Run make dashboard.")
        else:
            output.write_text(content)


if __name__ == "__main__":
    main()
