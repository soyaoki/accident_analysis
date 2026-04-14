"""
分析結果をPDFに出力する
"""

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image,
    Table, TableStyle, HRFlowable, PageBreak
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
import os

# ===== フォント登録 =====
FONT_PATH = "/home/ubuntu/.local/share/fonts/NotoSansJP.ttf"
pdfmetrics.registerFont(TTFont("NotoSansJP", FONT_PATH))

OUT_DIR = "output"
PDF_PATH = "output/分析提案書_ADAS.pdf"

# ===== スタイル =====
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
                  textColor=colors.HexColor("#1a5276"),
                  borderPad=(0,0,2,0))
h2_style      = S("H2",      fontSize=12, leading=18, spaceBefore=10, spaceAfter=4,
                  textColor=colors.HexColor("#1a5276"))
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

W, H = A4
CONTENT_W = W - 28*mm

def img(fname, width=CONTENT_W, caption=None):
    path = os.path.join(OUT_DIR, fname)
    elems = [Image(path, width=width, height=width * 0.62)]
    if caption:
        elems.append(Paragraph(caption, caption_style))
    return elems

def section_rule():
    return HRFlowable(width=CONTENT_W, thickness=1,
                      color=colors.HexColor("#aed6f1"), spaceAfter=4)

def kpi_table(data):
    """data = [(value, label, color_hex), ...]"""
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
        ("ALIGN",       (0,0), (-1,-1), "CENTER"),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,0), (-1,0), [colors.HexColor("#f8f9fa")]),
        ("ROWBACKGROUNDS", (0,1), (-1,1), [colors.white]),
        ("BOX",         (0,0), (-1,-1), 0.5, colors.HexColor("#ddd")),
        ("INNERGRID",   (0,0), (-1,-1), 0.3, colors.HexColor("#eee")),
        ("TOPPADDING",  (0,0), (-1,-1), 6),
        ("BOTTOMPADDING",(0,0), (-1,-1), 6),
    ]))
    return t

def data_table(header, rows, col_widths=None):
    data = [header] + rows
    cw = col_widths or [CONTENT_W / len(header)] * len(header)
    t = Table(data, colWidths=cw)
    style = [
        ("BACKGROUND",   (0,0), (-1,0), colors.HexColor("#2980b9")),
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
    title="データ分析提案書 ADAS",
    author="分析資料",
)

story = []

# ----------------------------------------------------------------
# 表紙
# ----------------------------------------------------------------
story += [
    Spacer(1, 20*mm),
    Paragraph("データ分析提案書", title_style),
    Paragraph("「サポカーが防げなかった事故」の構造分析", subtitle_style),
    Paragraph("― 先進安全システム 次期開発優先事項の特定 ―", subtitle_style),
    Spacer(1, 8*mm),
    HRFlowable(width=CONTENT_W, thickness=2,
               color=colors.HexColor("#2980b9"), spaceAfter=8),
    Spacer(1, 6*mm),
    kpi_table([
        ("290,895件", "分析事故件数\n（2024年・全国）", "#2980b9"),
        ("1.76倍", "サポカー加害の\n相手死亡率（非サポカー比）", "#c0392b"),
        ("6.10%", "夜間歩行者事故\n死亡率（サポカー加害）", "#e67e22"),
        ("2050年", "A社 交通事故\n死者ゼロ目標", "#27ae60"),
    ]),
    Spacer(1, 8*mm),
    Paragraph(
        "出典: 警察庁 交通事故統計オープンデータ 2024年版（本票・補充票）<br/>"
        "分析ツール: Python（pandas / matplotlib）",
        note_style
    ),
    PageBreak(),
]

# ----------------------------------------------------------------
# 1. 背景と目的
# ----------------------------------------------------------------
story += [
    Paragraph("1. 分析の背景と目的", h1_style),
    section_rule(),
    Paragraph(
        "A社は「安全をすべての人へ」を掲げ、<b>2030年交通事故死者50%削減・2050年ゼロ</b>を"
        "目標に掲げている。先進安全システム（ADAS）を展開し、"
        "特に歩行者・二輪車などの脆弱利用者保護を重点テーマとしている。",
        body_style),
    Paragraph(
        "一方、「どのシナリオで効果が出ていないか」をデータで特定することが、"
        "次世代開発の優先度決定に不可欠である。本分析では警察庁 交通事故統計"
        "オープンデータ 2024年版（本票 290,895 件）を用い、<b>サポカー（ADAS搭載車）"
        "関与事故を非サポカーと比較</b>することで、現行 ADAS の介入空白ゾーンを特定する。",
        body_style),
    Spacer(1, 4*mm),
]

# ----------------------------------------------------------------
# 2. 図1: 逆説の発見
# ----------------------------------------------------------------
story += [
    Paragraph("2. 主要発見 ― サポカーの「逆説」", h1_style),
    section_rule(),
]
story += img("fig1_sapoca_paradox.png",
             caption="図1: サポカー装備車と非装備車の死亡事故率比較（当事者別分解）")

story += [
    Paragraph("【発見①】 サポカーの死亡事故率は全体的に非サポカーより高い", h2_style),
    data_table(
        ["指標", "サポカー", "非サポカー", "倍率"],
        [
            ["死亡事故率（全体）",    "1.416%", "0.888%", "1.59倍"],
            ["自分（A）の死亡率",    "0.266%", "0.222%", "1.20倍（≒同等）"],
            ["相手（B）の死亡率",    "1.043%", "0.593%", "1.76倍 ⚠"],
            ["歩行者（B）の死亡率",  "3.843%", "2.694%", "1.43倍 ⚠"],
        ],
        col_widths=[65*mm, 38*mm, 38*mm, 35*mm]
    ),
    Spacer(1, 4*mm),
    Paragraph(
        "⚑ <b>残存事故バイアス（Residual Crash Bias）の仮説</b><br/>"
        "AEB が軽微な追突・出会い頭を未然防止した結果、"
        "統計に残る事故は「AEB でも止まれなかった高速・歩行者事故」に絞り込まれ、"
        "見かけ上の死亡率が上昇する。<b>これは ADAS が効いている証拠であり、"
        "同時に次に克服すべき課題のシグナルである。</b>",
        insight_style),
    Spacer(1, 4*mm),
    Paragraph("【交絡因子の検証】", h2_style),
    Paragraph(
        "「サポカーに乗る層は高齢者が多いのでは」という交絡を Mann-Whitney U 検定で確認した。",
        body_style),
    data_table(
        ["交絡因子", "サポカー", "非サポカー", "検定結果"],
        [
            ["ドライバー年齢（平均）", "47.6歳", "48.0歳", "p=0.058 → 有意差なし"],
            ["エアバッグ装備率",       "8.3%",  "5.2%",  "サポカーの方が高い"],
        ],
        col_widths=[52*mm, 36*mm, 36*mm, 52*mm]
    ),
    Spacer(1, 4*mm),
    Paragraph("【残存バイアスの定量的証拠】", h2_style),
    Paragraph(
        "軽微な事故がAEBで除かれているなら、統計に残る事故の損壊分布が重い方向にシフトするはずである。",
        body_style),
    data_table(
        ["損壊程度", "サポカー", "非サポカー"],
        [
            ["大破＋中破（重大）", "17.3%", "12.7%"],
            ["小破＋損壊なし（軽微）", "82.8%", "87.3%"],
        ],
        col_widths=[70*mm, 43*mm, 43*mm]
    ),
    Paragraph(
        "サポカーは統計に残った事故のうち重大損壊の割合が非サポカーより高く（+4.6pt）、"
        "仮説と整合する。受動安全（エアバッグ装備率）はサポカーの方が高いため、"
        "装備差による説明も困難であり、残存バイアスの存在を支持する。",
        body_style),
    PageBreak(),
]

# ----------------------------------------------------------------
# 3. 図2: 介入空白ゾーン
# ----------------------------------------------------------------
story += [
    Paragraph("3. ADASの「介入空白ゾーン」― 残存事故の発生条件", h1_style),
    section_rule(),
]
story += img("fig2_adas_gap.png",
             caption="図2: 速度帯・昼夜・天候別の相手B死亡率ヒートマップ")

story += [
    Paragraph("【発見②】 夜間×歩行者でリスクが高まる傾向", h2_style),
    data_table(
        ["シナリオ", "サポカー（歩行者死亡率）", "非サポカー", "差分", "有意性"],
        [
            ["昼間", "2.43%", "1.53%", "+0.90pt", "* p=0.037"],
            ["夜間", "6.10%", "4.34%", "+1.76pt", "n.s. p=0.089"],
        ],
        col_widths=[38*mm, 46*mm, 36*mm, 28*mm, 28*mm]
    ),
    Spacer(1, 3*mm),
    Paragraph(
        "夜間の歩行者事故死亡率は昼間の約2.5倍に達する。ただし夜間の差については "
        "サポカーのサンプルが607件と少なく（Cohen's h=0.066）、"
        "2024年単年では統計的有意差を確認できなかった（p=0.089）。"
        "傾向として存在する可能性は否定できず、継続的なデータ蓄積による検証が必要である。",
        body_style),
    PageBreak(),
]

# ----------------------------------------------------------------
# 4. 図3: 事故パターン
# ----------------------------------------------------------------
story += [
    Paragraph("4. 事故発生パターン ― 予防安全の優先度マップ", h1_style),
    section_rule(),
]
story += img("fig3_accident_pattern.png",
             caption="図3: 曜日・時間帯・月別・年代別の事故発生パターン")

story += [
    Paragraph("【発見③】 高齢ドライバーで課題が集中", h2_style),
    Paragraph(
        "・ 70代サポカードライバーが加害の場合、相手死亡率が全年代最高<br/>"
        "・ 月別では冬季（1〜2月）に死亡率が上昇（路面凍結・視界不良）<br/>"
        "・ 深夜帯（0〜4時）の死亡事故率が突出して高い（件数は少ないが致死性が高い）",
        bullet_style),
    Spacer(1, 3*mm),
    Paragraph(
        "高齢ドライバー向けサポカー普及が進む中、"
        "このセグメントでの AEB 効果を最大化することが"
        "A社の2030年目標達成に直結する。",
        body_style),
    PageBreak(),
]

# ----------------------------------------------------------------
# 5. 図4: 提案
# ----------------------------------------------------------------
story += [
    Paragraph("5. データドリブン提案 ― 次期開発優先事項", h1_style),
    section_rule(),
]
story += img("fig4_proposal.png",
             caption="図4: 分析結果から導く ADAS 次期開発3本柱")

story += [
    Paragraph("優先事項まとめ", h2_style),
    data_table(
        ["優先度", "テーマ", "根拠データ", "A社戦略との接続"],
        [
            ["①",
             "夜間歩行者\n検知の強化",
             "夜間歩行者死亡率\nサポカー 6.10%",
             "次世代ADAS\n全方位センシング"],
            ["②",
             "高齢ドライバー\nシナリオ対策",
             "70代サポカー加害の\n相手死亡率が最高",
             "サポカー普及ターゲット\n（高齢者）の課題解消"],
            ["③",
             "データドリブン\n効果測定基盤",
             "サポカー占有率4%\n→普及で構造変化",
             "ユーザーインザループ\n開発の実装"],
        ],
        col_widths=[18*mm, 42*mm, 52*mm, 60*mm]
    ),
    Spacer(1, 4*mm),
]

# ----------------------------------------------------------------
# 6. 手法・データ
# ----------------------------------------------------------------
story += [
    Paragraph("6. 分析手法・データ", h1_style),
    section_rule(),
    Paragraph("統計的検定サマリー", h2_style),
    data_table(
        ["比較", "p値", "有意性", "Cohen's h"],
        [
            ["相手B死亡率（全体）",     "1.25e-08", "***", "0.050（小）"],
            ["歩行者死亡率（人対車両）", "9.36e-03", "**",  "0.065（小）"],
            ["昼間×歩行者死亡率",       "3.66e-02", "*",   "0.067（小）"],
            ["夜間×歩行者死亡率",       "0.089",    "n.s.","0.066（小）"],
            ["車両相互・B死亡率",       "5.51e-06", "***", "0.043（小）"],
        ],
        col_widths=[68*mm, 28*mm, 20*mm, 40*mm]
    ),
    Paragraph(
        "p値は大サンプル（29万件）の影響を受けやすいため効果量（Cohen's h）を併記した。"
        "全項目で h < 0.1（小）であり、差の統計的有意性は確認されるものの実質的な大きさは小さい。"
        "夜間×歩行者は2024年単年ではn.s.（検出力不足）。",
        body_style),
    Spacer(1, 4*mm),
    Paragraph("ロジスティック回帰（交絡因子の一括制御）", h2_style),
    Paragraph(
        "地形（市街地人口集中 / 市街地その他 / 非市街地）・昼夜・天候・高齢者フラグを共変量として"
        "ロジスティック回帰を実施。都市/地方の偏りを制御してもサポカーの効果が残るか検証した。",
        body_style),
    data_table(
        ["変数", "OR", "95%CI", "p値"],
        [
            ["サポカー",        "1.458", "[1.086, 1.956]", "0.012 **"],
            ["夜間",            "2.881", "[2.470, 3.361]", "<0.001 ***"],
            ["非市街地",        "2.328", "[1.960, 2.764]", "<0.001 ***"],
            ["雨雪",            "0.797", "[0.652, 0.974]", "0.027 *"],
            ["高齢者（65歳以上）", "0.860", "[0.731, 1.012]", "n.s."],
        ],
        col_widths=[52*mm, 20*mm, 48*mm, 36*mm]
    ),
    Paragraph(
        "交絡制御後もサポカーのOR=1.458は有意に残存し、擬似相関による説明を否定できる。"
        "また非市街地OR=2.328（歩行者死亡率9.03% vs 市街地人口集中2.48%）が新たな課題として浮上。"
        "郊外・地方の高速移動シナリオが次期ADAS開発の重点領域となる。",
        body_style),
    Spacer(1, 4*mm),
    data_table(
        ["項目", "内容"],
        [
            ["データソース",   "警察庁 交通事故統計オープンデータ 2024年版"],
            ["分析対象",       "本票 290,895件 / 補充票 59,963件 / 高速票 6,181件"],
            ["主要変数",       "サポカー区分、事故内容、人身損傷程度（A/B）、事故類型、昼夜、天候、速度規制、年齢"],
            ["分析ツール",     "Python（pandas 3.0 / matplotlib 3.10）"],
            ["手法",           "層別比較分析、ヒートマップ、残存事故バイアスの仮説検証"],
            ["コード管理",     "uv / GitHub"],
        ],
        col_widths=[42*mm, CONTENT_W - 42*mm]
    ),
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
print(f"✓ PDF 生成完了: {PDF_PATH}")
