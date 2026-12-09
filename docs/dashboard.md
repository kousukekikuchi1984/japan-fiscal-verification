# 制度検証ダッシュボード

2026年分（令和8年分） · 法令参照日 2026-12-09

東京都・協会けんぽ東京支部、夫婦35歳、本人給与600万円。算出所得税段階の部分手取り。

[前提を変えて比較する](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#scenarios) · [比較結果JSON](../findings/scenarios.json)

![各反例の前後と回復に向かう部分手取りの変化](dashboard-preview.svg)

単調性の反例 **2件** · 給与の観測点 **4,206点** · Veilの有限探索 **2モデル**

[P001 個人](#p001) · [P003 世帯](#p003) · [P002・P004 限界負担と段差](#p002) · [検証一覧](#検証一覧) · [証明と探索](#証明と探索)

## P003

**世帯の単調性 · 反例あり**

配偶者特別控除が38万円から36万円へ減少。

| 境界の位置 | 配偶者給与 | 部分手取り |
|---|---:|---:|
| 直前 | 1,690,000円 | 6,487,685円 |
| 直後 | 1,690,001円 | 6,485,686円 |

部分手取りの減少 **1,999円**。回復する給与は **1,692,000円**。

[Fiscal.spouseStep](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/Fiscal.lean#L112) · [反例JSON](../findings/static.json) · [出典台帳](../sources/catalog.json)

<details>
<summary>前提条件と出典</summary>

- 給与所得のみ、夫婦35歳、本人給与600万円、他の税額控除なし
- 協会けんぽ東京、翌月給与控除。本人標準報酬50万円、配偶者は探索区間ごとに14.2万円または17万円。雇用保険等の控除は対象外
- 算出所得税段階。復興特別所得税、住民税、給付、最終納付額の丸めを除く

[articles.json](../ir/articles.json) · [catalog.json](../sources/catalog.json) · [1410.html](../sources/1410.html) · [1199.html](../sources/1199.html) · [2260.html](../sources/2260.html) · [tokyo.pdf](../sources/tokyo.pdf) · [tokyo-r7.pdf](../sources/tokyo-r7.pdf) · [1191.html](../sources/1191.html) · [1195.html](../sources/1195.html)

</details>

## P001

**配偶者個人の単調性 · 反例あり**

課税標準の千円未満切捨て。

| 境界の位置 | 配偶者給与 | 部分手取り |
|---|---:|---:|
| 直前 | 2,069,836円 | 1,780,999円 |
| 直後 | 2,069,837円 | 1,780,950円 |

部分手取りの減少 **49円**。回復する給与は **2,069,886円**。

[Fiscal.individualStep](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/Fiscal.lean#L128) · [反例JSON](../findings/static.json) · [出典台帳](../sources/catalog.json)

<details>
<summary>前提条件と出典</summary>

- 給与所得のみ、夫婦35歳、本人給与600万円、他の税額控除なし
- 協会けんぽ東京、翌月給与控除。本人標準報酬50万円、配偶者は探索区間ごとに14.2万円または17万円。雇用保険等の控除は対象外
- 算出所得税段階。復興特別所得税、住民税、給付、最終納付額の丸めを除く

[articles.json](../ir/articles.json) · [catalog.json](../sources/catalog.json) · [1410.html](../sources/1410.html) · [1199.html](../sources/1199.html) · [2260.html](../sources/2260.html) · [tokyo.pdf](../sources/tokyo.pdf) · [tokyo-r7.pdf](../sources/tokyo-r7.pdf)

</details>

## 検証一覧

| 命題 | 対象 | 状態 |
|---|---|---|
| [P001](#p001) | 配偶者個人 | 反例あり |
| [P002](#p002) | 個人と世帯、給与の増分1円 | 測定済み |
| [P003](#p003) | 夫婦世帯 | 反例あり |
| [P004](#p004) | 給与所得・控除・算出税額 | 測定済み |
| P005 | 配分・時期 | 未検証 |
| P006 | 複数制度の資格・例外 | 未検証 |
| P007 | 法改正差分 | 未検証 |

## P002

1円の増収に対する限界負担。観測区間での負担増の最大値は 1円あたり 3,000倍。

## P004

給与を1円増やすと部分手取りが下がる観測点。同じ探索区間の隣接点を比較。

| 配偶者給与 | 評価対象 | 部分手取りの減少 | 負担増 ÷ 1円 |
|---:|---|---:|---:|
| 1,690,001円 | 夫婦世帯 | 1,999円 | 2,000倍 |
| 2,069,837円 | 配偶者個人 | 49円 | 50倍 |
| 2,069,837円 | 夫婦世帯 | 49円 | 50倍 |
| 2,070,001円 | 夫婦世帯 | 2,999円 | 3,000倍 |
| 2,070,837円 | 配偶者個人 | 49円 | 50倍 |
| 2,070,837円 | 夫婦世帯 | 49円 | 50倍 |
| 2,071,837円 | 配偶者個人 | 49円 | 50倍 |
| 2,071,837円 | 夫婦世帯 | 49円 | 50倍 |

[全観測データ](../findings/curve.csv) · [観測指標JSON](../findings/observatory.json)

## 証明と探索

### TAX-ROUNDING

**同じ千円区分内で算出所得税額が等しい · 証明済み**

算出所得税額が等しい。依存公理 0 件。

[Fiscal.withinThousand](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/Fiscal.lean#L47) · [証明JSON](../findings/proof.json)

- 非負整数の二つの課税標準の千円未満切捨て結果が等しい

### T001

**標準報酬の随時改定は7月に反映 · 有限探索で違反0**

初期状態から 8 状態を探索。

[Revision](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/models/veil/Revision.lean#L6) · [探索JSON](../findings/temporal.json)

- 4月に固定給変動、随時改定の全要件成立、期間中は在職継続

### T002

**加入対象の雇用と被扶養者認定の排他性 · 有限探索で違反0**

初期状態から 3 状態を探索。

[Employment](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/models/veil/Revision.lean#L33) · [探索JSON](../findings/temporal.json)

- 適用雇用への就職時に扶養離脱。扶養認定は外部審査済みのイベント

制度解釈はレビュー待ち。

[判定方法](methodology.md) · [READMEに戻る](../README.md)
