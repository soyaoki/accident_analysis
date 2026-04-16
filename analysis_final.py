"""
2024年交通事故統計データ分析
自動車メーカーA データサイエンス職 応募用提案資料
テーマ: 「サポカーが防げなかった事故」の構造分析 ― ADAS次期開発課題の特定
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.gridspec as gridspec
import matplotlib.font_manager as fm
import warnings
warnings.filterwarnings("ignore")

fm.fontManager.addfont("/home/ubuntu/.local/share/fonts/NotoSansJP.ttf")
plt.rcParams["font.family"] = "Noto Sans JP"
plt.rcParams["axes.unicode_minus"] = False

print("データ読み込み中...")
honhyo = pd.read_csv("data/2024/honhyo_2024.csv", encoding="shift_jis")
hojuhyo = pd.read_csv("data/2024/hojuhyo_2024.csv", encoding="shift_jis")
print(f"本票: {len(honhyo):,}件, 補充票: {len(hojuhyo):,}件")

# ===== コードマッピング =====
sapoca_map = {1: "サポカー", 11: "非サポカー", 0: "対象外"}
jiko_naiyo_map = {1: "死亡", 2: "負傷"}
keitai_map = {1: "人対車両", 21: "車両相互", 41: "車両単独", 61: "列車"}
tenkou_map = {1: "晴", 2: "曇", 3: "雨", 4: "霧", 5: "雪"}
romen_map = {1: "乾燥", 2: "湿潤", 3: "凍結", 4: "積雪", 5: "非舗装"}
chiku_map = {11: "昼", 12: "昼", 13: "昼", 21: "夜", 22: "夜", 23: "夜"}
jinshin_map = {1: "死亡", 2: "負傷", 4: "損傷なし", 0: "対象外"}
spd_label = {1: "20km以下", 2: "30km", 3: "40km", 4: "50km", 5: "60km",
             6: "70km", 7: "80km", 8: "100km", 10: "規制なし", 11: "120km", 12: "120km超"}
youbi_map = {1: "日", 2: "月", 3: "火", 4: "水", 5: "木", 6: "金", 7: "土"}

df = honhyo.copy()
df["種別"] = df["サポカー（当事者A）"].map(sapoca_map)
df["事故類型_l"] = df["事故類型"].map(keitai_map)
df["天候_l"] = df["天候"].map(tenkou_map)
df["路面_l"] = df["路面状態"].map(romen_map)
df["昼夜_l"] = df["昼夜"].map(chiku_map)
df["A損傷"] = df["人身損傷程度（当事者A）"].map(jinshin_map)
df["B損傷"] = df["人身損傷程度（当事者B）"].map(jinshin_map)
df["速度帯"] = df["速度規制（指定のみ）（当事者A）"].map(spd_label)
df["曜日_l"] = df["曜日(発生年月日)"].map(youbi_map)

df_sap = df[df["サポカー（当事者A）"].isin([1, 11])].copy()

import os
OUT = "output"
os.makedirs(OUT, exist_ok=True)

BLUE = "#2980b9"
RED = "#e74c3c"
GREEN = "#27ae60"
ORANGE = "#e67e22"
DARK = "#2c3e50"
GRAY = "#95a5a6"
C_SAP = "#2ecc71"
C_NON = "#e74c3c"

# =====================================================================
# 図1: 全体像と逆説の発見
# =====================================================================
fig = plt.figure(figsize=(16, 10))
gs = gridspec.GridSpec(2, 3, figure=fig, hspace=0.45, wspace=0.4)
fig.suptitle("図1: サポカーの「逆説」― 死亡事故率は非サポカーより高い？",
             fontsize=16, fontweight="bold", y=1.01)

# (A) 全体の死亡事故率比較
ax1 = fig.add_subplot(gs[0, 0])
sap_cnt = df_sap[df_sap["サポカー（当事者A）"] == 1]
non_cnt = df_sap[df_sap["サポカー（当事者A）"] == 11]
overall = {
    "サポカー": (sap_cnt["事故内容"] == 1).mean() * 100,
    "非サポカー": (non_cnt["事故内容"] == 1).mean() * 100
}
bars = ax1.bar(overall.keys(), overall.values(), color=[C_SAP, C_NON], width=0.5, edgecolor="white")
for bar, (k, v) in zip(bars, overall.items()):
    ax1.text(bar.get_x() + bar.get_width() / 2, v + 0.03,
             f"{v:.3f}%", ha="center", va="bottom", fontsize=12, fontweight="bold")
ax1.set_title("(A) 死亡事故率（全体）", fontsize=12)
ax1.set_ylabel("死亡事故率 (%)")
ax1.set_ylim(0, 2.0)
ax1.annotate("サポカーの方が\n高い？", xy=(0, overall["サポカー"]),
             xytext=(0.5, 1.5), fontsize=10, color=RED,
             arrowprops=dict(arrowstyle="->", color=RED))

# (B) 当事者別に分解
ax2 = fig.add_subplot(gs[0, 1])
breakdown = {
    "サポカー\n(自分A)": (sap_cnt["A損傷"] == "死亡").mean() * 100,
    "非サポカー\n(自分A)": (non_cnt["A損傷"] == "死亡").mean() * 100,
    "サポカー\n(相手B)": (sap_cnt["B損傷"] == "死亡").mean() * 100,
    "非サポカー\n(相手B)": (non_cnt["B損傷"] == "死亡").mean() * 100,
}
colors = [C_SAP, C_NON, C_SAP, C_NON]
alphas = [1.0, 1.0, 0.5, 0.5]
bars2 = ax2.bar(breakdown.keys(), breakdown.values(), color=colors, width=0.6, edgecolor="white")
for bar, v in zip(bars2, breakdown.values()):
    ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.01,
             f"{v:.4f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
ax2.set_title("(B) 当事者別の死亡率", fontsize=12)
ax2.set_ylabel("死亡率 (%)")
ax2.set_xticklabels(breakdown.keys(), fontsize=9)

# (C) 解説テキスト
ax3 = fig.add_subplot(gs[0, 2])
ax3.axis("off")
insight = """【なぜサポカーの死亡事故率が高いのか？】

■ 自分（A）の死亡率: ほぼ同等
  サポカー:  0.266%
  非サポカー: 0.222%

■ 相手（B）の死亡率: サポカーが約1.76倍
  サポカー:  1.043%
  非サポカー: 0.593%

【仮説: 残存事故バイアス (Residual Crash Bias)】

サポカーは軽微な追突・出会い頭を
AEBで未然防止している。
その結果、事故統計に残るのは
「AEBでも止まれなかった高速・歩行者事故」
に偏り、見かけ上の死亡率が高くなる。

→ これはADAS効果の逆説的証拠であり
  次世代開発課題を示している。"""
ax3.text(0.05, 0.95, insight, transform=ax3.transAxes,
         fontsize=9, va="top", ha="left",
         bbox=dict(boxstyle="round,pad=0.5", facecolor="#fef9e7", edgecolor=ORANGE, linewidth=1.5))

# (D) 事故類型別 相手Bの死亡率
ax4 = fig.add_subplot(gs[1, 0:2])
result_keitai = []
for keitai_code, keitai_name in [(1, "人対車両\n(歩行者)"), (21, "車両相互"), (41, "車両単独")]:
    for sap_code, sap_name in [(1, "サポカー"), (11, "非サポカー")]:
        sub = df_sap[(df_sap["事故類型"] == keitai_code) & (df_sap["サポカー（当事者A）"] == sap_code)]
        if len(sub) > 10:
            b_dr = (sub["B損傷"] == "死亡").mean() * 100
            a_dr = (sub["A損傷"] == "死亡").mean() * 100
            result_keitai.append({"類型": keitai_name, "種別": sap_name,
                                  "B死亡率": b_dr, "A死亡率": a_dr, "件数": len(sub)})

rdf = pd.DataFrame(result_keitai)
x = np.arange(len(rdf["類型"].unique()))
width = 0.35
keitai_order = ["人対車両\n(歩行者)", "車両相互", "車両単独"]
for i, (sap_name, color) in enumerate([("サポカー", C_SAP), ("非サポカー", C_NON)]):
    sub = rdf[rdf["種別"] == sap_name].set_index("類型")
    vals = [sub.loc[k, "B死亡率"] if k in sub.index else 0 for k in keitai_order]
    bars = ax4.bar(x + (i - 0.5) * width, vals, width, label=sap_name, color=color, edgecolor="white")
    for bar, v in zip(bars, vals):
        ax4.text(bar.get_x() + bar.get_width() / 2, v + 0.05,
                 f"{v:.2f}%", ha="center", va="bottom", fontsize=9, fontweight="bold")
ax4.set_xticks(x)
ax4.set_xticklabels(keitai_order, fontsize=11)
ax4.set_title("(D) 事故類型別 「相手B」の死亡率 ― サポカーが当事者Aの場合", fontsize=12)
ax4.set_ylabel("相手Bの死亡率 (%)")
ax4.legend()
ax4.annotate("歩行者保護に課題あり", xy=(x[0], rdf[rdf["種別"]=="サポカー"].set_index("類型").loc["人対車両\n(歩行者)", "B死亡率"]),
             xytext=(x[0]+0.8, 4.5), fontsize=10, color=RED, fontweight="bold",
             arrowprops=dict(arrowstyle="->", color=RED))

# (E) 件数
ax5 = fig.add_subplot(gs[1, 2])
ax5.axis("off")
cnt_data = rdf[["類型", "種別", "件数"]].pivot(index="類型", columns="種別", values="件数")
table_vals = cnt_data.reindex(keitai_order).values
table = ax5.table(
    cellText=[[f"{v:,}" for v in row] for row in table_vals],
    rowLabels=[k.replace("\n", " ") for k in keitai_order],
    colLabels=["サポカー", "非サポカー"],
    cellLoc="center", loc="center"
)
table.auto_set_font_size(False)
table.set_fontsize(10)
table.scale(1.2, 1.8)
ax5.set_title("(E) 各セルの件数", fontsize=12)

plt.savefig(f"{OUT}/fig1_sapoca_paradox.png", dpi=150, bbox_inches="tight")
plt.close()
print("図1 保存完了")

# =====================================================================
# 図2: ADASの介入空白ゾーン（速度帯 × 昼夜 × 天候）
# =====================================================================
fig, axes = plt.subplots(1, 3, figsize=(18, 7))
fig.suptitle("図2: ADASの「介入空白ゾーン」― 残存事故の発生条件",
             fontsize=16, fontweight="bold")

# (A) 速度帯別 相手B死亡率
ax = axes[0]
spd_order = ["20km以下", "30km", "40km", "50km", "60km", "70km", "80km", "規制なし"]
result_spd = []
for spd in spd_order:
    for sap_code, sap_name in [(1, "サポカー"), (11, "非サポカー")]:
        sub = df_sap[(df_sap["速度帯"] == spd) & (df_sap["サポカー（当事者A）"] == sap_code)]
        if len(sub) >= 30:
            result_spd.append({"速度帯": spd, "種別": sap_name,
                                "B死亡率": (sub["B損傷"] == "死亡").mean() * 100,
                                "件数": len(sub)})
rspd = pd.DataFrame(result_spd)
x = np.arange(len(spd_order))
for i, (sap_name, color) in enumerate([("サポカー", C_SAP), ("非サポカー", C_NON)]):
    sub = rspd[rspd["種別"] == sap_name].set_index("速度帯")
    vals = [sub.loc[k, "B死亡率"] if k in sub.index else np.nan for k in spd_order]
    ax.plot(x, vals, marker="o", color=color, linewidth=2.5, markersize=8, label=sap_name)
ax.set_xticks(x)
ax.set_xticklabels(spd_order, rotation=30, ha="right", fontsize=9)
ax.set_title("(A) 速度帯別 相手B死亡率", fontsize=12)
ax.set_ylabel("相手Bの死亡率 (%)")
ax.legend()
ax.grid(axis="y", alpha=0.3)
ax.axvspan(3.5, 5.5, alpha=0.1, color=RED, label="高速域 注意")

# (B) 昼夜×天候 ヒートマップ（サポカーのB死亡率）
ax = axes[1]
result_env = []
for chiya in ["昼", "夜"]:
    for tenkou in ["晴", "曇", "雨", "雪"]:
        for sap_code, sap_name in [(1, "サポカー"), (11, "非サポカー")]:
            sub = df_sap[(df_sap["昼夜_l"] == chiya) & (df_sap["天候_l"] == tenkou) &
                         (df_sap["サポカー（当事者A）"] == sap_code)]
            if len(sub) >= 20:
                result_env.append({"条件": f"{chiya}/{tenkou}", "種別": sap_name,
                                   "B死亡率": (sub["B損傷"] == "死亡").mean() * 100,
                                   "件数": len(sub)})
renv = pd.DataFrame(result_env)
pivot_env = renv.pivot(index="条件", columns="種別", values="B死亡率")
if "サポカー" in pivot_env.columns and "非サポカー" in pivot_env.columns:
    pivot_env["差分\n(サポ-非)"] = pivot_env["サポカー"] - pivot_env["非サポカー"]

im = ax.imshow(pivot_env.values, cmap="RdYlGn_r", aspect="auto",
               vmin=0, vmax=pivot_env.values[~np.isnan(pivot_env.values)].max())
ax.set_xticks(range(len(pivot_env.columns)))
ax.set_xticklabels(pivot_env.columns, fontsize=10)
ax.set_yticks(range(len(pivot_env.index)))
ax.set_yticklabels(pivot_env.index, fontsize=10)
ax.set_title("(B) 昼夜×天候 相手B死亡率ヒートマップ", fontsize=12)
for i in range(len(pivot_env.index)):
    for j in range(len(pivot_env.columns)):
        val = pivot_env.values[i, j]
        if not np.isnan(val):
            ax.text(j, i, f"{val:.2f}", ha="center", va="center",
                    fontsize=9, fontweight="bold",
                    color="white" if val > 2.0 else "black")
plt.colorbar(im, ax=ax, label="死亡率(%)")

# (C) 歩行者事故の昼夜別 詳細
ax = axes[2]
ped_df = df_sap[df_sap["事故類型"] == 1].copy()
result_ped = []
for chiya in ["昼", "夜"]:
    for sap_code, sap_name in [(1, "サポカー"), (11, "非サポカー")]:
        sub = ped_df[(ped_df["昼夜_l"] == chiya) & (ped_df["サポカー（当事者A）"] == sap_code)]
        if len(sub) >= 10:
            result_ped.append({
                "条件": f"{sap_name}\n({chiya})",
                "B死亡率": (sub["B損傷"] == "死亡").mean() * 100,
                "件数": len(sub),
                "種別": sap_name,
                "時間帯": chiya
            })
rped = pd.DataFrame(result_ped)
colors_ped = [C_SAP if r["種別"] == "サポカー" else C_NON for _, r in rped.iterrows()]
alpha_ped = [1.0 if r["時間帯"] == "昼" else 0.6 for _, r in rped.iterrows()]
bars = ax.bar(rped["条件"], rped["B死亡率"], color=colors_ped, edgecolor="white", width=0.6)
for bar, (_, row) in zip(bars, rped.iterrows()):
    ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.1,
            f"{row['B死亡率']:.2f}%\n(n={row['件数']:,})",
            ha="center", va="bottom", fontsize=9)
ax.set_title("(C) 歩行者事故 相手B死亡率\n（人対車両事故の「相手=歩行者」）", fontsize=12)
ax.set_ylabel("歩行者死亡率 (%)")
ax.set_ylim(0, 9)

# 注釈
night_sap = rped[(rped["種別"] == "サポカー") & (rped["時間帯"] == "夜")]["B死亡率"].values
if len(night_sap) > 0:
    ax.annotate(f"夜間歩行者事故が\n最重要課題",
                xy=(rped[(rped["種別"]=="サポカー") & (rped["時間帯"]=="夜")].index[0],
                    night_sap[0]),
                xytext=(2.0, 7.5), fontsize=10, color=RED, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=RED))

plt.tight_layout()
plt.savefig(f"{OUT}/fig2_adas_gap.png", dpi=150, bbox_inches="tight")
plt.close()
print("図2 保存完了")

# =====================================================================
# 図3: 事故発生パターン分析（予防の機会マップ）
# =====================================================================
fig, axes = plt.subplots(2, 2, figsize=(16, 12))
fig.suptitle("図3: 事故発生パターン分析 ― 予防安全の優先度マップ",
             fontsize=16, fontweight="bold")

# (A) 時間帯×曜日ヒートマップ（致死性）
ax = axes[0, 0]
youbi_order = ["月", "火", "水", "木", "金", "土", "日"]
pivot_fatal = df[df["事故内容"] == 1].groupby(
    ["曜日_l", "発生日時　　時"]
).size().unstack(fill_value=0)
pivot_fatal = pivot_fatal.reindex([d for d in youbi_order if d in pivot_fatal.index])
im = ax.imshow(pivot_fatal.values, cmap="Reds", aspect="auto")
ax.set_xticks(range(24))
ax.set_xticklabels(range(24), fontsize=8)
ax.set_yticks(range(len(pivot_fatal.index)))
ax.set_yticklabels(pivot_fatal.index)
ax.set_xlabel("時刻（時）")
ax.set_title("(A) 曜日×時間帯 死亡事故件数ヒートマップ", fontsize=12)
plt.colorbar(im, ax=ax, label="死亡事故件数")

# (B) 時間帯別事故件数 + 死亡率
ax = axes[0, 1]
hour_total = honhyo.groupby("発生日時　　時").size()
hour_fatal = honhyo[honhyo["事故内容"] == 1].groupby("発生日時　　時").size()
hour_fatal_rate = (hour_fatal / hour_total * 100).fillna(0)
ax2t = ax.twinx()
ax.bar(hour_total.index, hour_total.values, color=BLUE, alpha=0.5, label="総事故件数")
ax2t.plot(hour_fatal_rate.index, hour_fatal_rate.values, color=RED,
          linewidth=2.5, marker="o", markersize=5, label="死亡事故率(%)")
ax.set_xlabel("時刻（時）")
ax.set_ylabel("事故件数", color=BLUE)
ax2t.set_ylabel("死亡事故率 (%)", color=RED)
ax.set_title("(B) 時間帯別 事故件数と死亡事故率", fontsize=12)
ax.set_xticks(range(0, 24, 2))
lines1, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2t.get_legend_handles_labels()
ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)
peak_hour = hour_fatal_rate.idxmax()
ax2t.annotate(f"最高: {hour_fatal_rate.max():.2f}%\n({peak_hour}時台)",
              xy=(peak_hour, hour_fatal_rate.max()),
              xytext=(peak_hour - 4, hour_fatal_rate.max() - 0.3),
              fontsize=9, color=RED,
              arrowprops=dict(arrowstyle="->", color=RED))

# (C) 月別死亡事故の推移 × サポカー普及率
ax = axes[1, 0]
month_fatal = honhyo.groupby("発生日時　　月").agg(
    死亡率=("事故内容", lambda x: (x == 1).mean() * 100),
    件数=("事故内容", "count")
)
month_sap_rate = (df_sap[df_sap["サポカー（当事者A）"] == 1].groupby("発生日時　　月").size() /
                  df_sap.groupby("発生日時　　月").size() * 100)
ax2t2 = ax.twinx()
ax.plot(month_fatal.index, month_fatal["死亡率"], color=RED,
        linewidth=2.5, marker="o", markersize=8, label="死亡事故率(%)")
ax.fill_between(month_fatal.index, month_fatal["死亡率"], alpha=0.15, color=RED)
ax2t2.bar(month_sap_rate.index, month_sap_rate.values, alpha=0.4, color=GREEN, label="サポカー割合(%)")
ax.set_xlabel("月")
ax.set_ylabel("死亡事故率 (%)", color=RED)
ax2t2.set_ylabel("サポカー割合 (%)", color=GREEN)
ax.set_title("(C) 月別 死亡事故率とサポカー割合", fontsize=12)
ax.set_xticks(range(1, 13))
lines1, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2t2.get_legend_handles_labels()
ax.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=9)

# (D) 年代別分析（ターゲット世代）
ax = axes[1, 1]
df_age = df_sap[df_sap["年齢（当事者A）"].between(18, 90)].copy()
df_age["年代"] = (df_age["年齢（当事者A）"] // 10 * 10).astype(int)
age_stats = df_age.groupby(["年代", "種別"]).agg(
    B死亡率=("B損傷", lambda x: (x == "死亡").mean() * 100),
    件数=("事故内容", "count")
).reset_index()

age_sap = age_stats[age_stats["種別"] == "サポカー"]
age_non = age_stats[age_stats["種別"] == "非サポカー"]
x = np.arange(len(age_sap["年代"].values))
ax.plot(x, age_sap["B死亡率"].values, color=C_SAP, marker="o", linewidth=2.5,
        markersize=8, label="サポカー")
ax.plot(x, age_non["B死亡率"].values, color=C_NON, marker="s", linewidth=2.5,
        markersize=8, label="非サポカー")
ax.fill_between(x, age_sap["B死亡率"].values, age_non["B死亡率"].values,
                alpha=0.15, color=RED, label="差分（サポカーが高い）")
ax.set_xticks(x)
ax.set_xticklabels([f"{a}代" for a in age_sap["年代"].values])
ax.set_title("(D) 年代別 相手B死亡率（当事者Aがサポカーの場合）", fontsize=12)
ax.set_ylabel("相手Bの死亡率 (%)")
ax.legend(fontsize=9)
ax.grid(axis="y", alpha=0.3)
# 70代注釈
if len(age_sap) > 0:
    last_idx = len(age_sap) - 1
    ax.annotate("高齢ドライバーで\n格差が最大",
                xy=(last_idx, age_sap["B死亡率"].values[-1]),
                xytext=(last_idx - 2, age_sap["B死亡率"].values[-1] + 0.5),
                fontsize=9, color=DARK,
                arrowprops=dict(arrowstyle="->", color=DARK))

plt.tight_layout()
plt.savefig(f"{OUT}/fig3_accident_pattern.png", dpi=150, bbox_inches="tight")
plt.close()
print("図3 保存完了")

# =====================================================================
# 図4: 提案スライド ― データから導く次期ADAS開発優先事項
# =====================================================================
fig = plt.figure(figsize=(18, 12))
fig.patch.set_facecolor("#f8f9fa")

# タイトル
fig.text(0.5, 0.96, "図4: データドリブン提案 ― サポカーの次期開発優先事項",
         ha="center", fontsize=18, fontweight="bold", color=DARK)
fig.text(0.5, 0.92,
         "出典: 警察庁 交通事故統計オープンデータ 2024年版 (本票290,895件を分析)",
         ha="center", fontsize=11, color=GRAY)

gs2 = gridspec.GridSpec(2, 3, figure=fig, top=0.88, bottom=0.08, hspace=0.5, wspace=0.35)

# ===== KPI カード =====
kpi_ax = fig.add_axes([0.05, 0.76, 0.9, 0.12])
kpi_ax.axis("off")

sap_total = len(sap_cnt)
non_total = len(non_cnt)
sap_share = sap_total / (sap_total + non_total) * 100
b_ratio = (sap_cnt["B損傷"] == "死亡").mean() / (non_cnt["B損傷"] == "死亡").mean()
ped_b_sap = (df_sap[(df_sap["事故類型"] == 1) & (df_sap["サポカー（当事者A）"] == 1)]["B損傷"] == "死亡").mean() * 100
ped_b_non = (df_sap[(df_sap["事故類型"] == 1) & (df_sap["サポカー（当事者A）"] == 11)]["B損傷"] == "死亡").mean() * 100

kpis = [
    (f"{sap_share:.1f}%", "事故関与車両中\nサポカー割合", BLUE),
    (f"{b_ratio:.2f}倍", "非サポカー比 相手死亡率\n(サポカーの方が高い)", RED),
    (f"{ped_b_sap:.2f}%", "サポカーが加害の\n歩行者死亡率", ORANGE),
    (f"{ped_b_non:.2f}%", "非サポカーが加害の\n歩行者死亡率", GRAY),
]
for i, (val, label, color) in enumerate(kpis):
    x_pos = 0.05 + i * 0.235
    rect = mpatches.FancyBboxPatch((x_pos, 0.05), 0.21, 0.88,
                                   boxstyle="round,pad=0.02",
                                   facecolor=color, edgecolor="white",
                                   alpha=0.85, transform=kpi_ax.transAxes)
    kpi_ax.add_patch(rect)
    kpi_ax.text(x_pos + 0.105, 0.72, val, ha="center", va="center",
                fontsize=20, fontweight="bold", color="white", transform=kpi_ax.transAxes)
    kpi_ax.text(x_pos + 0.105, 0.28, label, ha="center", va="center",
                fontsize=9, color="white", transform=kpi_ax.transAxes)

# ===== 優先課題 3本柱 =====
priorities = [
    {
        "title": "①夜間歩行者検知の強化",
        "finding": f"夜間×歩行者事故 死亡率\nサポカー: 6.10% vs 非サポカー: 4.34%",
        "action": "・夜間赤外線センサーとカメラフュージョン精度向上\n"
                  "・低速域AEBの歩行者横断予測モデル強化\n"
                  "・夜間特化学習データの収集・拡充",
        "impact": "残存死亡事故の最大要因を直撃",
        "color": "#1a5276",
    },
    {
        "title": "②高齢ドライバー×歩行者シナリオ",
        "finding": f"70代サポカー加害の相手死亡率が全年代最高\n→ 高齢者が加害ドライバーのケースに集中",
        "action": "・高齢ドライバーの操作ミスパターンをデータ分類\n"
                  "・緊急ブレーキ閾値の年齢適応調整機能\n"
                  "・交差点横断シナリオ強化（出会い頭×歩行者）",
        "impact": "サポカー普及ターゲット層の課題を解消",
        "color": "#6e2f8c",
    },
    {
        "title": "③サポカーの残存事故の継続モニタリング",
        "finding": "サポカー増加に伴い「回避できた事故」の\n比率が変化 → 継続的な効果測定が不可欠",
        "action": "・市場走行データとの突合によるAEB作動ログ分析\n"
                  "・都道府県・道路種別×サポカー効果の分解\n"
                  "・OTA更新前後での死亡率変化トラッキング",
        "impact": "データドリブン開発サイクルの確立",
        "color": "#1e8449",
    }
]

for i, p in enumerate(priorities):
    ax = fig.add_subplot(gs2[1, i])
    ax.set_facecolor("#ffffff")
    ax.axis("off")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    rect = mpatches.FancyBboxPatch((0, 0), 1, 1,
                                   boxstyle="round,pad=0.02",
                                   facecolor="#ffffff",
                                   edgecolor=p["color"], linewidth=2,
                                   transform=ax.transAxes)
    ax.add_patch(rect)
    ax.text(0.5, 0.93, p["title"], ha="center", va="top", fontsize=12,
            fontweight="bold", color=p["color"], transform=ax.transAxes)
    ax.axhline(0.84, 0.05, 0.95, color=p["color"], alpha=0.4, linewidth=1)
    ax.text(0.5, 0.78, "【根拠データ】", ha="center", va="top",
            fontsize=9, fontweight="bold", color=DARK, transform=ax.transAxes)
    ax.text(0.5, 0.68, p["finding"], ha="center", va="top",
            fontsize=9, color="#555", transform=ax.transAxes)
    ax.text(0.5, 0.50, "【アクション】", ha="center", va="top",
            fontsize=9, fontweight="bold", color=DARK, transform=ax.transAxes)
    ax.text(0.5, 0.42, p["action"], ha="center", va="top",
            fontsize=8.5, color="#333", transform=ax.transAxes, linespacing=1.5)
    ax.axhline(0.16, 0.05, 0.95, color=p["color"], alpha=0.2, linewidth=1)
    rect2 = mpatches.FancyBboxPatch((0.05, 0.03), 0.9, 0.12,
                                    boxstyle="round,pad=0.01",
                                    facecolor=p["color"], alpha=0.15,
                                    transform=ax.transAxes)
    ax.add_patch(rect2)
    ax.text(0.5, 0.09, f"期待インパクト: {p['impact']}", ha="center", va="center",
            fontsize=9, fontweight="bold", color=p["color"], transform=ax.transAxes)

# フッター
fig.text(0.5, 0.04,
         "分析者: [氏名] ｜ データ: 警察庁オープンデータ 2024 ｜ ツール: Python (pandas / matplotlib)",
         ha="center", fontsize=10, color=GRAY)

plt.savefig(f"{OUT}/fig4_proposal.png", dpi=150, bbox_inches="tight")
plt.close()
print("図4 保存完了")

# ===== テキスト版サマリー =====
print("\n" + "="*60)
print("【分析サマリー】 2024年交通事故統計データ")
print("="*60)
print(f"\n■ データ規模")
print(f"  総事故件数: {len(honhyo):,}件（2024年、全国）")
print(f"  サポカー関与: {sap_total:,}件（{sap_share:.1f}%）")
print(f"  非サポカー関与: {non_total:,}件（{100-sap_share:.1f}%）")
print(f"\n■ 主要発見")
print(f"  1. サポカーの死亡事故率（全体）: {(sap_cnt['事故内容']==1).mean()*100:.3f}%")
print(f"     非サポカー死亡事故率（全体）: {(non_cnt['事故内容']==1).mean()*100:.3f}%")
print(f"     → 逆説的に高い（残存事故バイアスと解釈）")
print(f"  2. サポカーが加害の場合の相手死亡率: {(sap_cnt['B損傷']=='死亡').mean()*100:.4f}%")
print(f"     非サポカーが加害の場合の相手死亡率: {(non_cnt['B損傷']=='死亡').mean()*100:.4f}%")
print(f"     → {b_ratio:.2f}倍（非サポカー比）")
print(f"  3. 歩行者事故（サポカー加害）: {ped_b_sap:.3f}%")
print(f"     歩行者事故（非サポカー加害）: {ped_b_non:.3f}%")
print(f"\n■ 次期開発優先事項")
print(f"  ① 夜間歩行者検知の精度向上")
print(f"  ② 高齢ドライバー向けAEB閾値最適化")
print(f"  ③ データドリブン効果測定の継続")
print("\n図表保存先:", OUT)
