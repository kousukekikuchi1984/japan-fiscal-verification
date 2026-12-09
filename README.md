# japan-fiscal-verification

日本の制度仕様と評価命題を分けて検査する、令和8年分のローカル検証リポジトリ。所得税法の参照時点は2026年12月9日。令和8年12月1日施行の控除特例を適用する。

<!-- dashboard-summary:start -->

## 制度検証ダッシュボード

[![給与を1円増やしたときの部分手取りの段差。タップすると操作版を開きます。](docs/dashboard-preview.svg)](https://kousukekikuchi1984.github.io/japan-fiscal-verification/)

[操作版を開く](https://kousukekikuchi1984.github.io/japan-fiscal-verification/) · [前提を変えて比較](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#scenarios) · [GitHubで読む](docs/dashboard.md)

| 主張 | 検証結果 | 根拠 |
|---|---|---|
| [P001 配偶者個人の単調性](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#p001) | 給与 2,069,836 → 2,069,837円、部分手取り −49円 | [Lean反例](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/Fiscal.lean#L128) · [JSON](findings/static.json) |
| [P003 世帯の単調性](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#p003) | 給与 1,690,000 → 1,690,001円、部分手取り −1,999円 | [Lean反例](https://github.com/kousukekikuchi1984/japan-fiscal-verification/blob/main/Fiscal.lean#L112) · [JSON](findings/static.json) |
| [同じ千円区分内で算出所得税額が等しい](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#tax-rounding) | Leanで証明済み | [検証JSON](findings/proof.json) |
| [標準報酬の随時改定は7月に反映](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#t001) | Veilで到達8状態を探索、違反0件 | [検証JSON](findings/temporal.json) |
| [加入対象の雇用と被扶養者認定の排他性](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#t002) | Veilで到達3状態を探索、違反0件 | [検証JSON](findings/temporal.json) |

東京都・協会けんぽ東京支部、夫婦35歳、本人給与600万円。算出所得税段階の部分手取り。住民税・復興特別所得税・給付・最終納付額の丸めは対象外。

[P002 限界負担](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#p002) · [P004 段差](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#p004) · [P001〜P007の検証状態](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#properties)

<!-- dashboard-summary:end -->

## 再現

Ubuntuで Git、curl、unzip、make、Python 3、jsonschema、clang、lld、libc++-dev、libc++abi-dev、[Elan](https://github.com/leanprover/elan) を用意し、リポジトリ直下で実行する。初回はLeanとLake依存の取得にネットワークが必要。

```sh
make verify
make model-check
make report
make dashboard
python3 tools/validate.py
```

Lean 4.35.0、Veilはlakefile.toml記載のコミット、推移依存はlake-manifest.jsonで固定。Lean標準ライブラリの自然数と符号付き整数で計算する。Mathlibの追加依存はない。

`make dashboard` は検証済みのJSONとCSVからダッシュボードとREADMEの要約を生成する。ローカルでは `python3 -m http.server 3000 --bind 127.0.0.1 --directory docs` で配信し、`http://127.0.0.1:3000/` を開く。公開操作版は GitHub Pages で `main` の `/docs` から配信する。

## 前提の比較

[前提を変えて比較](https://kousukekikuchi1984.github.io/japan-fiscal-verification/#scenarios)では、配偶者の年収を130万円から230万円の範囲で1円単位で入力し、1円増収したときの部分手取りと減少時の回復点を調べられる。本人の給与と報酬等級、配偶者の報酬等級、双方の介護保険第2号区分、本人が配偶者控除・配偶者特別控除を申告するかを選べる。

世帯では子どもなし、または国内居住・同一生計・所得なしの子ども1人を選べる。12月31日時点の年齢区分は16歳未満、16〜18歳、19〜22歳。本人が扶養控除を申告すると仮定する。所得税の控除額は順に0円、38万円、63万円。児童手当などの給付は対象外。[所得税法第2条・第84条・第85条](https://laws.e-gov.go.jp/law/340AC0000000033) · [時点版の条文索引](ir/articles.json)

令和8年分と協会けんぽ東京支部を固定し、給与天引きに適用した令和7・8年度の料額表を使う。選んだ等級・加入・介護保険区分は期間を通じて一定。本人の給与と等級の組み合わせは3件、配偶者の等級は評価対象ごとに3件。加入や等級が年収に連動して変わるケースは対象外。

`make verify` が [Scenarios.lean](Scenarios.lean) を実行し、[固定条件の比較結果](findings/scenarios.json) と [年収を入力するための計算表](findings/salary-lookup.json) を生成する。後者はLeanで1円ずつ評価し、値が変わる点を保存する。ブラウザーで参照して任意の入力値に対応する。個人の追加探索は入力した年収から1,000円分、元の水準への回復探索は段差直後から4,100円分。`make dashboard` で両方の結果を操作版に反映する。

## 結果の読み方

[検証表](findings/report.md)は配偶者の年収を1円増やす比較。本人と配偶者それぞれの給与所得、基礎控除、本人が適用する配偶者控除・配偶者特別控除、給与天引き保険料を計算する。個人の評価対象は配偶者。世帯の評価対象は両者の合計。[証明と計算](Fiscal.lean)には国税庁2260の例、同じ千円区分内で算出税額が等しい一般定理、二つの具体的反例がある。

東京都新宿区、通年居住、法律婚・同一生計、夫婦とも35歳、民間の一般被保険者、給与のみ、賞与・他の所得・税額控除なし。本人給与600万円。配偶者については二つの局所区間を探索する。双方とも加入中、前年12月から等級一定。特定適用事業所の短時間労働者の判定は通常労働者の4分の3未満・無期契約・非学生・最低賃金減額特例なしの12月時点に限定する。

年額の給与天引きは前年12月～当年11月分の健康保険・厚生年金・子ども子育て支援金。対象月別に東京支部の料率を適用し、各折半額の50銭以下を切り捨てる。標準報酬月額は本人50万円、配偶者はP003区間14.2万円、P001区間17万円。給与増分による等級変更は生じないと仮定する。雇用保険料とその所得控除、住民税、復興特別所得税、申告納税額の最終丸め、給付は対象外。結果は算出所得税段階の部分手取りである。

[所得別データ](findings/curve.csv)と[観測指標](findings/observatory.json)は実行時に生成する。P002は1円増分に対する負担増の分数。P004で数えるのは隣り合う円額間の落差。異なる探索区間の端同士は比較しない。全法制に占める形式化率は分母未定義。P005、制度横断のP006、改正比較P007は未完了。

## 出典とレビュー

[sources/catalog.json](sources/catalog.json)のURL・取得日時・SHA-256から原資料を特定できる。圧縮JSONのハッシュは解凍した本文に対する値。法令の公布日、施行日、版ID、条項号と原文は[条文索引](ir/articles.json)に収録した。行政資料は取得時のHTML・PDFを保存。条文索引は関連条文を抽出したレビュー用IRで、税額計算は人が資料と照合するLean定義である。

```sh
python3 tools/sources.py
python3 tools/sources.py /tmp/fiscal-new-snapshot
python3 tools/rules.py > /tmp/fiscal-articles.json
```

再取得先には新規ディレクトリを指定する。改正時は新旧双方を保存し、適用年と経過措置を審査してからモデルを切り替える。証明・Veilの有限状態探索・公式例との一致はそれぞれ証拠の種類が異なる。法的解釈はレビュー待ち。

## 時間モデルと残存課題

[Veilモデル](models/veil/Revision.lean)は日本年金機構の随時改定例に合わせ、4月に給与が変動し全要件成立、4～6月の標準報酬据置、7月改定を検査する。昇給・減給の両方向を対象に、他の改定・退職がない期間を固定する。別のイベント単位のモデルで就職・退職・扶養認定・離脱の排他性を検査する。扶養認定イベントは外部審査後の決定を表す。

次段階は①被扶養者認定と実際の資格取得・喪失日の照合、②雇用保険・復興特別所得税・住民税と最終端数処理、③公式世帯計算例を使った統合回帰、④改正前スナップショットでの同条件再実行、⑤未確定解釈の専門家レビュー。各資料の利用条件は出典サイトに従う。

## 記録された実行

Veilの月次モデルは初期状態から到達した8状態、雇用・扶養イベントモデルは3状態を探索し、各不変条件の違反は0件。[有限探索の記録](findings/temporal.json)。一般定理の証明記録は [proof.json](findings/proof.json)、命題の定義は [properties.json](ir/properties.json) にある。制度解釈のレビュー状況は pending。独自コードのライセンスはMIT。
