"""
分析結果をPDFに出力する（5ステップ ADAS ギャップ分析版）
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image,
    Table, TableStyle, HRFlowable, PageBreak, KeepTogether
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import os

# ===== フォント登録 =====
FONT_PATH = "/home/ubuntu/.local/share/fonts/NotoSansJP.ttf"
pdfmetrics.registerFont(TTFont("NotoSansJP", FONT_PATH))

OUT_DIR  = "output"
PDF_PATH = "output/分析提案書_ADAS.pdf"

# ===== スタイル定義 =====
styles = getSampleStyleSheet()

def S(name, **kwargs):
    base = kwargs.pop("parent", "Normal")
    return ParagraphStyle(name, parent=styles[base],
                          fontName="NotoSansJP", **kwargs)

title_style   = S("Title",   fontSize=20, leading=28, alignment=TA_CENTER,
                  textColor=colors.HexColor("#1a252f"), spaceAfter=4)
subtitle_style= S("Sub",     fontSize=12, leading=18, alignment=TA_CENTER,
                  textColor=colors.HexColor("#555"), spaceAfter=2)
h1_style      = S("H1",      fontSize=14, leading=20, spaceBefore=14, spaceAfter=6,
                  textColor=colors.HexColor("#1a5276"))
h2_style      = S("H2",      fontSize=11, leading=17, spaceBefore=8, spaceAfter=4,
                  textColor=colors.HexColor("#2471a3"))
body_style    = S("Body",    fontSize=9.5, leading=16, spaceAfter=4)
caption_style = S("Cap",     fontSize=8.5, leading=13, alignment=TA_CENTER,
                  textColor=colors.HexColor("#555"), spaceAfter=8)
bullet_style  = S("Bullet",  fontSize=9.5, leading=16, leftIndent=14, spaceAfter=3,
                  bulletIndent=4)
kpi_val_style = S("KpiVal",  fontSize=22, leading=26, alignment=TA_CENTER,
                  textColor=colors.HexColor("#c0392b"))
kpi_lbl_style = S("KpiLbl",  fontSize=8,  leading=12, alignment=TA_CENTER,
                  textColor=colors.HexColor("#555"))
note_style    = S("Note",    fontSize=8,  leading=13, alignment=TA_CENTER,
                  textColor=colors.HexColor("#888"), spaceBefore=10)
insight_style = S("Insight", fontSize=9.5, leading=16, spaceAfter=4,
                  textColor=colors.HexColor("#1a252f"),
                  backColor=colors.HexColor("#fef9e7"),
                  borderPad=6, borderColor=colors.HexColor("#f39c12"),
                  borderWidth=0.5)
warn_style    = S("Warn",    fontSize=9,  leading=14, spaceAfter=4,
                  textColor=colors.HexColor("#7b241c"),
                  backColor=colors.HexColor("#fdedec"),
                  borderPad=5, borderColor=colors.HexColor("#c0392b"),
                  borderWidth=0.5)

W, H = A4
CONTENT_W = W - 28*mm

def img(fname, width=CONTENT_W, height_ratio=0.60, caption=None):
    path = os.path.join(OUT_DIR, fname)
    elems = [Image(path, width=width, height=width * height_ratio)]
    if caption:
        elems.append(Paragraph(caption, caption_style))
    return elems

def section_rule():
    return HRFlowable(width=CONTENT_W, thickness=1,
                      color=colors.HexColor("#aed6f1"), spaceAfter=4)

def kpi_table(data):
    cells = []
    for val, lbl, c in data:
        cells.append([
            Paragraph(val, ParagraphStyle("kv", parent=kpi_val_style,
                                          textColor=colors.HexColor(c),
                                          fontName="NotoSansJP")),
            Paragraph(lbl, kpi_lbl_style)
        ])
    col_w = CONTENT_W / len(data)
    tdata = [[c[0] for c in cells], [c[1] for c in cells]]
    t = Table(tdata, colWidths=[col_w]*len(data))
    t.setStyle(TableStyle([
        ("ALIGN",          (0,0), (-1,-1), "CENTER"),
        ("VALIGN",         (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,0), (-1,0), [colors.HexColor("#f8f9fa")]),
        ("ROWBACKGROUNDS", (0,1), (-1,1), [colors.white]),
        ("BOX",            (0,0), (-1,-1), 0.5, colors.HexColor("#ddd")),
        ("INNERGRID",      (0,0), (-1,-1), 0.3, colors.HexColor("#eee")),
        ("TOPPADDING",     (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",  (0,0), (-1,-1), 6),
    ]))
    return t

def data_table(header, rows, col_widths=None, header_color="#2980b9"):
    data = [header] + rows
    cw = col_widths or [CONTENT_W / len(header)] * len(header)
    t = Table(data, colWidths=cw)
    style = [
        ("BACKGROUND",   (0,0), (-1,0), colors.HexColor(header_color)),
        ("TEXTCOLOR",    (0,0), (-1,0), colors.white),
        ("FONTNAME",     (0,0), (-1,-1), "NotoSansJP"),
        ("FONTSIZE",     (0,0), (-1,-1), 9),
        ("ALIGN",        (0,0), (-1,-1), "CENTER"),
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1),
         [colors.HexColor("#eaf4fb"), colors.white]),
        ("BOX",          (0,0), (-1,-1), 0.5, colors.HexColor("#aaa")),
        ("INNERGRID",    (0,0), (-1,-1), 0.3, colors.HexColor("#ccc")),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
    ]
    t.setStyle(TableStyle(style))
    return t

# ===== ドキュメント組み立て =====
doc = SimpleDocTemplate(
    PDF_PATH,
    pagesize=A4,
    leftMargin=14*mm, rightMargin=14*mm,
    topMargin=14*mm, bottomMargin=14*mm,
    title="データ分析提案書 ADAS カバレッジ・ギャップ分析",
    author="分析資料",
)

story = []

# ================================================================
# 表紙
# ================================================================
story += [
    Spacer(1, 16*mm),
    Paragraph("データ分析提案書", title_style),
    Paragraph("現行ADASがカバーできているシナリオと、", subtitle_style),
    Paragraph("まだ手が届いていないシナリオはどこか", subtitle_style),
    Spacer(1, 3*mm),
    Paragraph("― 警察庁 交通事故統計オープンデータ 2024年版（29万件）を用いた", subtitle_style),
    Paragraph("5ステップ ADAS カバレッジ・ギャップ分析 ―", subtitle_style),
    Spacer(1, 8*mm),
    HRFlowable(width=CONTENT_W, thickness=2,
               color=colors.HexColor("#2980b9"), spaceAfter=8),
    Spacer(1, 4*mm),
    kpi_table([
        ("290,895件", "分析対象\n（2024年・全国）", "#2980b9"),
        ("293件",     "最大死亡シナリオ\n（夜間×歩行者×市街地）", "#c0392b"),
        ("n.s.",      "夜間歩行者シナリオの\nADAS差（p=0.37）", "#e67e22"),
        ("1.730倍",   "交絡制御後\nサポカーOR", "#8e44ad"),
    ]),
    Spacer(1, 8*mm),
    Paragraph(
        "出典: 警察庁 交通事故統計オープンデータ 2024年版（本票・補充票）<br/>"
        "分析ツール: Python（pandas / statsmodels / matplotlib）",
        note_style
    ),
    PageBreak(),
]

# ================================================================
# 1. 分析概要
# ================================================================
story += [
    Paragraph("1. 分析の概要", h1_style),
    section_rule(),
    Paragraph("リサーチクエスチョン（RQ）", h2_style),
    Paragraph(
        "「<b>死亡事故ゼロに向けて、現行ADASがカバーできているシナリオと、"
        "まだ手が届いていないシナリオはどこか</b>」",
        insight_style),
    Paragraph("分析アプローチ：5ステップ", h2_style),
    data_table(
        ["Step", "内容", "目的"],
        [
            ["Step 1", "負担マップ（Burden Map）",
             "事故類型×昼夜×地形の18シナリオで死亡件数・死亡率を集計"],
            ["Step 2", "優先度マトリクス（Priority Matrix）",
             "件数×死亡率の2軸でシナリオを分類し最優先領域を特定"],
            ["Step 3", "ADASカバレッジ推定",
             "シナリオ別サポカー/非サポカーの死亡率差を統計検定"],
            ["Step 4", "介入空白ゾーンの特定",
             "「死亡負担が高く、ADASで差がないシナリオ」を介入空白と定義"],
            ["Step 5", "介入手段マッピング",
             "空白ゾーンへの技術・インフラ対応を定性整理"],
        ],
        col_widths=[18*mm, 62*mm, CONTENT_W - 80*mm]
    ),
    Spacer(1, 4*mm),
    Paragraph("データ", h2_style),
    data_table(
        ["ファイル", "内容", "件数"],
        [
            ["本票", "事故主記録（日時・場所・当事者情報）", "290,895件"],
            ["補充票", "3人以上絡む事故の補足情報", "59,963件"],
        ],
        col_widths=[30*mm, 100*mm, 36*mm]
    ),
    Spacer(1, 3*mm),
    Paragraph(
        "サポカー判定車両（サポカー＋非サポカー）に絞ると 253,832件。"
        "うちサポカー 10,167件（約4%）、非サポカー 243,665件（約96%）。"
        "シナリオ別分析はサポカーのサンプルが少ない（最小セル n=20以上を条件とした）。",
        body_style),
    PageBreak(),
]

# ================================================================
# 2. Step 1 + Step 2: 負担マップ & 優先度マトリクス
# ================================================================
story += [
    Paragraph("2. Step 1–2：死亡事故の負担マップと優先度マトリクス", h1_style),
    section_rule(),
]
story += img("step1_burden_map.png", height_ratio=0.45,
             caption="Step 1: 左＝死亡率ヒートマップ、右＝死亡件数ヒートマップ（全サポカー判定車両）")
story += [
    Paragraph("Step 1 主要発見", h2_style),
    data_table(
        ["ランク", "シナリオ", "件数", "B死亡件数", "B死亡率"],
        [
            ["#1", "人対車両 × 夜 × 市街地人口集中", "9,736", "293件", "3.01%"],
            ["#2", "車両相互 × 昼 × 非市街地",       "36,650", "221件", "0.60%"],
            ["#3", "人対車両 × 夜 × 市街地その他",   "4,465",  "177件", "3.96%"],
            ["#4", "車両相互 × 昼 × 市街地人口集中", "89,049", "165件", "0.19%"],
            ["#5", "人対車両 × 夜 × 非市街地",       "1,754",  "144件", "8.21%"],
        ],
        col_widths=[14*mm, 72*mm, 22*mm, 24*mm, 22*mm]
    ),
    Paragraph(
        "死亡件数（絶対数）で見ると<b>「夜間×歩行者×市街地人口集中」が最大（293件）</b>。"
        "死亡率（相対値）では非市街地が高いが件数は少ない（n=1,754）。"
        "件数と死亡率の両面を統合した優先度マトリクスに進む。",
        body_style),
    Spacer(1, 4*mm),
]
story += img("step2_priority_matrix.png", height_ratio=0.58,
             caption="Step 2: 件数×死亡率の2軸マトリクス（バブルサイズ＝B死亡件数）")
story += [
    Paragraph("Step 2 主要発見：最優先シナリオ群", h2_style),
    data_table(
        ["象限", "シナリオ", "判断"],
        [
            ["高件数×高死亡率\n【最優先】",
             "人対車両×夜×市街地人口集中\n車両相互×昼×非市街地",
             "件数・致死性ともに大きい。\n次ステップで ADAS 効果を検証"],
            ["低件数×高死亡率",
             "人対車両×夜×非市街地\n（死亡率8.21%、n=1,754）",
             "死亡率は高いが母数が少ない。\n地域・道路整備の問題も大"],
            ["高件数×低死亡率",
             "車両相互×昼×市街地各種\n（89,049〜56,869件）",
             "件数は大きいが死亡率は低い。\nADAS効果を確認しやすい領域"],
        ],
        col_widths=[36*mm, 64*mm, CONTENT_W - 100*mm]
    ),
    PageBreak(),
]

# ================================================================
# 3. Step 3 + Step 4: ADASカバレッジ & ギャップゾーン
# ================================================================
story += [
    Paragraph("3. Step 3–4：ADASカバレッジ推定と介入空白ゾーンの特定", h1_style),
    section_rule(),
    Paragraph("分析方法", h2_style),
    Paragraph(
        "各シナリオで<b>サポカー（当事者A）と非サポカーの相手B死亡率を比較</b>し、"
        "2標本z検定 + Cohen's h で差の有無と実質的な大きさを検定した。<br/>"
        "<b>正の差（サポカーの死亡率が高い）= 残存事故バイアス</b>：AEBが軽微事故を除いたため"
        "残存する事故が重篤化している証拠。差が有意 = AEBがそのシナリオで機能している間接証拠。<br/>"
        "<b>差が小さい/n.s. = ADASで選択的除外が起きていない</b>：AEBが作動していない、"
        "または軽微から重篤まですべての事故が残存している可能性。",
        body_style),
    Spacer(1, 2*mm),
]
story += img("step3_adas_coverage.png", height_ratio=0.55,
             caption="Step 3: シナリオ別サポカー-非サポカー死亡率差（*p<0.05, **p<0.01, ***p<0.001）")
story += [
    Paragraph("Step 3 主要発見：ADASカバレッジ対比", h2_style),
    data_table(
        ["シナリオ", "サポカー\nB死亡率", "非サポカー\nB死亡率", "差(S-N)", "p値", "評価"],
        [
            ["人対車両×昼×市街地その他",     "3.89%", "1.44%", "+2.45pt", "0.002 **",   "残存バイアス強"],
            ["車両相互×夜×市街地人口集中",   "1.08%", "0.38%", "+0.70pt", "0.001 ***",  "残存バイアス中"],
            ["車両相互×昼×非市街地",         "1.17%", "0.58%", "+0.59pt", "0.004 **",   "残存バイアス中"],
            ["車両相互×昼×市街地人口集中",   "0.44%", "0.19%", "+0.24pt", "0.004 **",   "残存バイアス中"],
            ["人対車両×夜×市街地人口集中",   "4.44%", "3.54%", "+0.90pt", "0.369 n.s.", "★ 差が有意でない"],
            ["人対車両×昼×市街地人口集中",   "1.07%", "1.19%", "-0.12pt", "0.816 n.s.", "★ 死亡率逆転"],
        ],
        col_widths=[55*mm, 22*mm, 22*mm, 20*mm, 24*mm, 31*mm]
    ),
    Spacer(1, 3*mm),
    Paragraph(
        "★ 注目: <b>最大死亡負担シナリオ「夜間×歩行者×市街地人口集中」（293件）は"
        "差が統計的に有意でない（p=0.369）</b>。"
        "昼間の歩行者シナリオでは残存バイアスが有意に観察されるのに対して、"
        "夜間では観察されない。これは「ADASが夜間歩行者事故では軽微なケースを"
        "選択的に除けていない可能性」を示唆する。",
        insight_style),
    Spacer(1, 3*mm),
]
story += img("step4_gap_zone.png", height_ratio=0.58,
             caption="Step 4: 介入空白ゾーン（横軸=B死亡件数、縦軸=死亡率差）")
story += [
    Paragraph("Step 4 主要発見：介入空白ゾーンの定義と特定", h2_style),
    Paragraph(
        "「<b>死亡件数が多く（優先度高）、かつADAS死亡率差が有意でない</b>」"
        "シナリオを介入空白ゾーンと定義する。",
        body_style),
    data_table(
        ["優先", "シナリオ", "B死亡件数", "死亡率差", "判定"],
        [
            ["#1", "人対車両×夜×市街地人口集中", "293件", "+0.90pt n.s.", "介入空白ゾーン"],
            ["#2", "人対車両×昼×市街地人口集中", "132件", "-0.12pt n.s.", "ADASが死亡抑制の可能性"],
            ["#3", "車両相互×夜×市街地人口集中", "116件", "+0.70pt ***",  "残存バイアス確認済"],
        ],
        col_widths=[14*mm, 62*mm, 24*mm, 32*mm, 36*mm]
    ),
    Paragraph(
        "昼間×歩行者×市街地で死亡率が逆転（サポカーの方が低い）しているのは、"
        "ADASが昼間は重篤事故も一部防いでいる可能性、または他の交絡によるもので、"
        "解釈には慎重さが必要である。",
        body_style),
    PageBreak(),
]

# ================================================================
# 4. Step 5: 提案
# ================================================================
story += [
    Paragraph("4. Step 5：介入手段マッピング", h1_style),
    section_rule(),
]
story += img("step5_intervention_map.png", height_ratio=0.50,
             caption="Step 5: 介入優先度マップ（左）と優先シナリオへの対応策（右）")
story += [
    Paragraph("優先介入シナリオと推奨アクション", h2_style),
    data_table(
        ["優先", "シナリオ", "推奨アクション"],
        [
            ["#1",
             "人対車両×夜\n×市街地人口集中\n（293件死亡）",
             "・夜間歩行者検知強化（赤外線+カメラフュージョン）\n"
             "・低速域AEB拡張（横断予測モデル強化）\n"
             "・市街地交差点向け横断歩行者速度推定"],
            ["#2",
             "車両相互×昼\n×非市街地\n（221件死亡）",
             "・高速域でのACC精度向上（カーブ先見通し）\n"
             "・長距離レーダーによる早期検知\n"
             "・非市街地の速度環境に対応したAEB閾値調整"],
            ["#3",
             "人対車両×夜\n×市街地その他\n（177件死亡）",
             "・交差点横断予測精度向上（V2X連携）\n"
             "・信号フェーズ連動AEB\n"
             "・生活道路特化センシングモデル"],
        ],
        col_widths=[14*mm, 44*mm, CONTENT_W - 58*mm]
    ),
    Spacer(1, 4*mm),
    Paragraph("ADASが効いているシナリオ（参考）", h2_style),
    data_table(
        ["シナリオ", "差（S-N）", "p値", "示唆"],
        [
            ["人対車両×昼×市街地その他", "+2.45pt", "0.002 **",  "AEB軽微事故抑制の最強証拠"],
            ["車両相互×夜×市街地人口集中", "+0.70pt", "0.001 ***", "夜間でも車両相互は効いている"],
            ["車両相互×昼×非市街地",     "+0.59pt", "0.004 **",  "追突系AEBが機能している"],
        ],
        col_widths=[60*mm, 24*mm, 24*mm, CONTENT_W - 108*mm]
    ),
    Paragraph(
        "「効いているシナリオ」のAEBは今後も普及・高度化することで死亡削減継続が期待できる。"
        "「介入空白ゾーン」では技術的な飛躍（夜間センシング精度、横断予測）が必要であり、"
        "現行ADASの延長線上の改良では解決しにくい。",
        body_style),
    PageBreak(),
]

# ================================================================
# 5. 補完分析：逆説の構造検証
# ================================================================
story += [
    Paragraph("5. 補完分析：残存事故バイアスの構造検証", h1_style),
    section_rule(),
    Paragraph(
        "5ステップ分析の前提となる「残存事故バイアス仮説」（ADASが軽微事故を除いた結果、"
        "残存事故が重篤化している）を別角度から確認した。",
        body_style),
    Paragraph("5-1. 発端：サポカーの死亡率逆説", h2_style),
    data_table(
        ["指標", "サポカー", "非サポカー", "倍率"],
        [
            ["相手（B）の死亡率", "1.043%", "0.593%", "1.76倍"],
            ["歩行者（B）の死亡率", "3.84%", "2.69%", "1.43倍"],
            ["自分（A）の死亡率", "0.266%", "0.222%", "≈ 同等"],
        ],
        col_widths=[60*mm, 38*mm, 38*mm, 28*mm]
    ),
    Spacer(1, 3*mm),
    Paragraph("5-2. 残存バイアスの間接証拠（3方向）", h2_style),
    data_table(
        ["検証方法", "観察値", "整合性"],
        [
            ["損壊程度（B車両）",
             "大破+中破: サポカー 23.8% vs 非 18.6%（+5.2pt）\n"
             "大破+中破: サポカー 17.2% vs 非 12.7%（A側 +4.5pt）",
             "○ B側の差がA側より大きい\n= 車体重量差では説明しにくい"],
            ["事故類型比率",
             "人対車両: +2.0pt / 車両相互: -1.6pt",
             "○ AEBが車両相互を防いだ構造と一致"],
            ["速度帯分布",
             "20〜60km帯が全てサポカーで少なく\n規制なし道路: +6.5pt",
             "△ 方向は一致、走行環境の偏り混在"],
        ],
        col_widths=[36*mm, 76*mm, CONTENT_W - 112*mm]
    ),
    Spacer(1, 3*mm),
    Paragraph("5-3. 交絡制御（ロジスティック回帰）", h2_style),
    Paragraph(
        "地形・昼夜・天候・高齢者フラグを共変量として一括制御。"
        "年齢分布は非有意（Mann-Whitney p=0.058）、エアバッグ装備率はサポカーの方が高い（8.3% vs 5.2%）。",
        body_style),
    data_table(
        ["変数", "OR", "95%CI", "p値"],
        [
            ["サポカー（全事故）",    "1.730", "[1.418, 2.111]", "<0.001 ***"],
            ["夜間",                  "2.881", "[2.470, 3.361]", "<0.001 ***"],
            ["非市街地",              "2.328", "[1.960, 2.764]", "<0.001 ***"],
            ["雨雪",                  "0.797", "[0.652, 0.974]", "0.027 *"],
            ["高齢者（65歳以上）",    "0.860", "[0.731, 1.012]", "n.s."],
            ["サポカー（車種・用途追加制御）", "1.986", "[1.626, 2.425]", "<0.001 ***"],
        ],
        col_widths=[65*mm, 20*mm, 48*mm, 33*mm]
    ),
    Paragraph(
        "交絡制御後もサポカーOR=1.730。"
        "「大型トラックがサポカー群に多い」という仮説は実データと逆（大型貨物1.8% vs 7.4%）であり、"
        "車種・用途を追加してもORは下がらない（1.730→1.986）。",
        body_style),
    Spacer(1, 3*mm),
    Paragraph("5-4. データの限界", h2_style),
    Paragraph(
        "<b>（1）</b> 横断面データのみ ―― 因果推論不可。AEBが実際に作動したかは不明。<br/>"
        "<b>（2）</b> 走行距離データなし ―― 曝露量補正不可。サポカーの走行距離が少なければ"
        "「1件あたりの絶対リスク」は低い可能性がある。<br/>"
        "<b>（3）</b> サポカーフラグの記録バイアス ―― 重大事故ほど正確に記録される可能性を排除できない。<br/>"
        "<b>（4）</b> サポカーサンプルが少ない（全体の約4%）―― 細かい層別の検出力が低く、"
        "夜間歩行者シナリオの差が n.s. にとどまる（p=0.089〜0.369）要因の一つ。<br/>"
        "<b>（5）</b> テレマティクス・AEB作動ログがあれば ―― AEB作動率や回避率を直接推定でき、"
        "公開統計データの限界を超えた分析が可能になる。",
        warn_style),
    PageBreak(),
]

# ================================================================
# 6. まとめ
# ================================================================
story += [
    Paragraph("6. まとめ", h1_style),
    section_rule(),
    Paragraph("RQ への回答", h2_style),
    data_table(
        ["区分", "代表シナリオ", "根拠"],
        [
            ["ADASがカバーできているシナリオ\n（残存バイアス観測済）",
             "人対車両×昼×市街地その他\n車両相互×昼・夜×各地形",
             "サポカーB死亡率が有意に高い（p<0.01）\n= AEBが軽微事故を選択的に除いている間接証拠"],
            ["ADASが手が届いていないシナリオ\n（介入空白ゾーン）",
             "人対車両×夜×市街地人口集中\n（293件死亡・最大負担）",
             "サポカー/非サポカーの差がn.s.（p=0.369）\n= AEBの軽微事故抑制効果が見えない"],
        ],
        col_widths=[54*mm, 60*mm, CONTENT_W - 114*mm]
    ),
    Spacer(1, 4*mm),
    Paragraph("示唆", h2_style),
    Paragraph(
        "現行ADASは昼間の車両相互・人対車両シナリオでは軽微事故を抑制している可能性を"
        "データが示している。一方、<b>夜間の歩行者シナリオ</b>では同様の統計的シグナルが見えず、"
        "死亡件数が最多のまま残存している。これは次世代ADASが解くべき最重要課題を示している。",
        body_style),
    Paragraph(
        "「防いだ事故」はカウントされないという構造的問題も存在する。"
        "AEB普及が進むほど残存事故が深刻化し、指標上は「悪化」に見えるため、"
        "AEB作動率や回避率を KPI に加えることも重要である。",
        body_style),
    Spacer(1, 6*mm),
    HRFlowable(width=CONTENT_W, thickness=1,
               color=colors.HexColor("#aed6f1"), spaceAfter=6),
    Paragraph(
        "本資料は警察庁公開データをもとに独自分析を行ったものです。<br/>"
        "A社の内部データ・機密情報は一切含みません。",
        note_style),
]

# ===== 生成 =====
doc.build(story)
print(f"PDF生成完了: {PDF_PATH}")
