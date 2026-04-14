# accident-analysis

警察庁 交通事故統計オープンデータ（2024年版）を用いた分析プロジェクト。  
サポカー（ADAS搭載車）関与事故の構造分析を通じて、現行ADASの介入空白ゾーンを特定する。

## ディレクトリ構成

```
accident_analysis/       # 本プロジェクト（ここ）
├── analysis_final.py
├── make_pdf.py
├── main.py
├── pyproject.toml
├── README.md
├── data/                # 入力データ（CSV・コードブック）※ git管理外
├── info/                # 参考資料（Qiita草稿・面接QA等）※ git管理外
└── output/              # 生成図表・PDF・提案書 ※ git管理外
```

## セットアップ

```bash
uv sync
```

## スクリプト

| ファイル | 内容 |
|---------|------|
| `analysis.py` | 探索的分析・図表生成（試行版） |
| `analysis_final.py` | 本番分析・図表生成（fig1〜fig4） |
| `make_pdf.py` | 分析結果をPDFに出力 |

## 実行手順

```bash
# 図表生成
uv run python analysis_final.py

# PDF生成
uv run python make_pdf.py
```

出力先: `../output/`

## データ

| ファイル | 説明 | 件数 |
|---------|------|------|
| `honhyo_2024.csv` | 本票（事故主記録） | 290,895件 |
| `hojuhyo_2024.csv` | 補充票（車両・人員補足） | 59,963件 |
| `kosokuhyo_2024.csv` | 高速票（高速道路事故） | 6,181件 |
| `codebook_2024.xlsx` | コードブック（コード定義） | — |
| `fileteigisyo_2024.xlsx` | ファイル定義書（列定義） | — |

出典: [警察庁 交通事故統計オープンデータ](https://www.npa.go.jp/publications/statistics/koutsuu/opendata/index_opendata.html)

## 主要な発見

- サポカーは**相手（B）の死亡率が非サポカーの1.76倍**（残存事故バイアスの影響）
- **夜間×歩行者**が最大リスクシナリオ（死亡率 6.10% vs 非サポカー 4.34%）
- **70代**サポカードライバーが加害の場合、相手死亡率が全年代最高

詳細: `../output/提案書.md` および `../output/分析提案書_ADAS.pdf`

## 環境

- Python 3.13
- pandas 3.0 / matplotlib 3.10 / reportlab 4.4
- パッケージ管理: [uv](https://docs.astral.sh/uv/)
