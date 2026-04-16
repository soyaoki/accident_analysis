# accident-analysis

警察庁 交通事故統計オープンデータ（2020・2024年版）を用いた分析プロジェクト。  
「2030年交通死者半減」目標に対し、現行ADASの介入空白と施策別削減効果を定量的に分析する。

## ディレクトリ構成

```
accident_analysis/       # 本プロジェクト（ここ）
├── analysis_final.py
├── analyze_stagnant_scenario.py
├── analyze_motorcycle.py
├── retrofit_itarda.py
├── simulate_retrofit.py
├── make_pdf.py
├── pyproject.toml
├── README.md
├── data/                # 入力データ（CSV・コードブック）※ git管理外
│   ├── 2020/
│   └── 2024/
├── info/                # 参考資料（Qiita草稿・求人情報等）※ git管理外
└── output/              # 生成図表・PDF ※ git管理外
```

## セットアップ

```bash
uv sync
```

## スクリプト（主要）

| ファイル | 内容 |
|---------|------|
| `analysis_final.py` | 本番分析・図表生成（fig1〜fig4、ロジスティック回帰含む） |
| `analyze_stagnant_scenario.py` | 停滞シナリオ（夜間×人対車両×低速）のサポカー別致死率比較 |
| `analyze_motorcycle.py` | 自動二輪ライダー死亡事故の傾向分析（2020 vs 2024） |
| `retrofit_itarda.py` | ITARDA No.133実測値を用いたADAS削減効果試算・半減シナリオ |
| `simulate_retrofit.py` | シナリオ別レトロフィット効果推計・図表生成 |
| `make_pdf.py` | 分析結果をPDFに出力 |

## 実行手順

```bash
# 本番図表生成
uv run python analysis_final.py

# 停滞シナリオ分析
uv run python analyze_stagnant_scenario.py

# ADAS削減試算
uv run python retrofit_itarda.py

# レトロフィット推計図表
uv run python simulate_retrofit.py

# PDF生成
uv run python make_pdf.py
```

出力先: `output/`

## データ

| ファイル | 説明 | 件数 |
|---------|------|------|
| `honhyo_2020.csv` | 本票 2020年 | 309,178件 |
| `honhyo_2024.csv` | 本票 2024年 | 290,895件 |
| `codebook_2024.xlsx` | コードブック（コード定義） | — |

出典: [警察庁 交通事故統計オープンデータ](https://www.npa.go.jp/publications/statistics/koutsuu/opendata/index_opendata.html)

## 主要な発見

- 2020→2024で死亡 -6.7%。「2030年半減」目標には大幅な遅れ（残り6年で1,206名削減が必要）
- 削減が進む「高速×郊外×車両単独」と、停滞する「夜間×市街地×低速×歩行者」の明暗が鮮明
- 死亡事故加害車両（四輪）の **91.3%** は非サポカー（2024年）
- ITARDA No.133実測値ベースでは、ADAS100%普及でも削減は**30%止まり**——普及率ではなく効果率の壁が上限を決める
- 「死亡率（死亡/事故件数）」はAEB普及世界では指標として成立しない構造的問題がある

参考文献: [ITARDA インフォメーション No.133](https://www.itarda.or.jp/contents/8685/info133.pdf)

## 環境

- Python 3.13
- pandas / matplotlib / statsmodels / numpy
- パッケージ管理: [uv](https://docs.astral.sh/uv/)
