# パイプライン

|段階|入力 → 出力|実行入口|
|---|---|---|
|取得|公的URL → 新規スナップショットとSHA-256|python3 tools/sources.py 新規ディレクトリ|
|抽出|e-Gov JSON → 法令版・条項号・モデル識別子|python3 tools/rules.py|
|静的検証|レビュー済みの整数演算 → 定理・公理監査・公式例|make verify|
|時間検証|イベントと不変条件 → 有限状態検査の記録|make model-check|
|集計|Lean評価値CSV → 反例・限界負担・回復給与|python3 tools/report.py および python3 tools/observatory.py|
|出力契約|JSON → スキーマ検査|python3 tools/validate.py|

人間による解釈を経る箇所は、抽出した条文とLeanの間、行政資料とVeilの間にある。法令改正を取得しても自動的に定数を書き換えない。

所得税率表は ir/tax-rate.json に解釈と根拠を記録し、tools/compile_rate.py が Fiscal/Rate.lean を生成する。make verify は生成物をバイト単位で照合する。他の控除や保険料は現段階ではLeanに直接記述している。
