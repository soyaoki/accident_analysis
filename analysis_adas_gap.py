"""
5ステップ ADAS カバレッジ・ギャップ分析
RQ: 死亡事故ゼロに向けて、現行ADASがカバーできているシナリオと、
    まだ手が届いていないシナリオはどこか
"""

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import matplotlib.font_manager as fm
from scipy import stats
import warnings
warnings.filterwarnings("ignore")

fm.fontManager.addfont("/home/ubuntu/.local/share/fonts/NotoSansJP.ttf")
plt.rcParams["font.family"] = "Noto Sans JP"
plt.rcParams["axes.unicode_minus"] = False

OUT = "output"
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------
# 色定義
# ------------------------------------------------------------------
C_SAP   = "#2ecc71"
C_NON   = "#e74c3c"
C_GAP   = "#e74c3c"
C_COVER = "#2980b9"
DARK    = "#2c3e50"
GRAY    = "#95a5a6"
ORANGE  = "#e67e22"

# ==================================================================
# データ読み込み
# ==================================================================
print("データ読み込み中...")
honhyo  = pd.read_csv("data/honhyo_2024.csv", encoding="shift_jis")
hojuhyo = pd.read_csv("data/hojuhyo_2024.csv", encoding="shift_jis")
print(f"本票: {len(honhyo):,}件, 補充票: {len(hojuhyo):,}件")

# コードマッピング
chiku_map   = {11:"昼", 12:"昼", 13:"昼", 21:"夜", 22:"夜", 23:"夜"}
chikei_map  = {1:"市街地人口集中", 2:"市街地その他", 3:"非市街地"}
keitai_map  = {1:"人対車両", 21:"車両相互", 41:"車両単独"}
jinshin_map = {1:"死亡", 2:"負傷", 4:"損傷なし", 0:"対象外"}
sapoca_map  = {1:"サポカー", 11:"非サポカー", 0:"対象外"}
spd_label   = {0:"不明", 1:"20km以下", 2:"30km", 3:"40km", 4:"50km",
               5:"60km", 6:"70km", 7:"80km", 8:"100km", 10:"規制なし",
               11:"120km", 12:"120km超"}

df = honhyo.copy()
df["昼夜_l"]  = df["昼夜"].map(chiku_map)
df["地形_l"]  = df["地形"].map(chikei_map)
df["類型_l"]  = df["事故類型"].map(keitai_map)
df["B損傷_l"] = df["人身損傷程度（当事者B）"].map(jinshin_map)
df["A損傷_l"] = df["人身損傷程度（当事者A）"].map(jinshin_map)
df["速度帯"]  = df["速度規制（指定のみ）（当事者A）"].map(spd_label)
df["種別"]    = df["サポカー（当事者A）"].map(sapoca_map)

# サポカー/非サポカーのみ
df_sap = df[df["サポカー（当事者A）"].isin([1, 11])].copy()
df_sap["is_sap"] = (df_sap["サポカー（当事者A）"] == 1).astype(int)
df_sap["B死亡"]  = (df_sap["B損傷_l"] == "死亡").astype(int)
df_sap["A死亡"]  = (df_sap["A損傷_l"] == "死亡").astype(int)
df_sap["死亡事故"] = (df_sap["事故内容"] == 1).astype(int)

# シナリオキー (事故類型 × 昼夜 × 地形)
df_sap["scenario"] = (
    df_sap["類型_l"].fillna("不明") + "×" +
    df_sap["昼夜_l"].fillna("不明") + "×" +
    df_sap["地形_l"].fillna("不明")
)

print(f"サポカー/非サポカー対象: {len(df_sap):,}件")
print(f"うちサポカー: {(df_sap['is_sap']==1).sum():,}件 / 非サポカー: {(df_sap['is_sap']==0).sum():,}件")

# ==================================================================
# Step 1: 負担マップ (Burden Map)
# 事故類型 × 昼夜 × 地形 ごとの全体死亡率と死亡件数
# ==================================================================
print("\n=== Step 1: 負担マップ ===")

keitai_order = ["人対車両", "車両相互", "車両単独"]
chiya_order  = ["昼", "夜"]
chikei_order = ["市街地人口集中", "市街地その他", "非市街地"]

# 全体（サポカー区分なし）で集計
df_all = df[
    df["類型_l"].isin(keitai_order) &
    df["昼夜_l"].isin(chiya_order) &
    df["地形_l"].isin(chikei_order)
].copy()
df_all["B死亡"] = (df_all["B損傷_l"] == "死亡").astype(int)

burden = df_all.groupby(["類型_l", "昼夜_l", "地形_l"]).agg(
    件数=("事故内容", "count"),
    死亡件数=("事故内容", lambda x: (x == 1).sum()),
    B死亡件数=("B死亡", "sum"),
    B死亡率=("B死亡", "mean"),
).reset_index()
burden["死亡率"] = burden["死亡件数"] / burden["件数"]
burden["scenario"] = burden["類型_l"] + "×" + burden["昼夜_l"] + "×" + burden["地形_l"]
burden = burden.sort_values("B死亡件数", ascending=False)

print("Top10 シナリオ（相手B死亡件数順）:")
print(burden[["scenario","件数","B死亡件数","B死亡率"]].head(10).to_string(index=False))

# 図: Step1 Burden Map (ヒートマップ)
fig, axes = plt.subplots(1, 2, figsize=(16, 6))
fig.suptitle("Step 1: 死亡事故の負担マップ\n（全サポカー判定車両、事故類型×昼夜×地形）",
             fontsize=14, fontweight="bold")

for ax_idx, (metric, title, fmt) in enumerate([
    ("B死亡率", "相手B死亡率 (%)", "{:.2f}%"),
    ("B死亡件数", "相手B死亡件数 (件)", "{:.0f}"),
]):
    ax = axes[ax_idx]
    pivot_data = {}
    for keitai in keitai_order:
        row = []
        for chiya in chiya_order:
            for chikei in chikei_order:
                sub = burden[
                    (burden["類型_l"] == keitai) &
                    (burden["昼夜_l"] == chiya) &
                    (burden["地形_l"] == chikei)
                ]
                val = sub[metric].values[0] if len(sub) > 0 else np.nan
                if metric == "B死亡率":
                    val = val * 100
                row.append(val)
        pivot_data[keitai] = row

    col_labels = [f"{ch}\n{ck[:3]}" for ch in chiya_order for ck in chikei_order]
    pivot_arr = np.array([pivot_data[k] for k in keitai_order], dtype=float)

    im = ax.imshow(pivot_arr, cmap="Reds", aspect="auto")
    ax.set_xticks(range(len(col_labels)))
    ax.set_xticklabels(col_labels, fontsize=9)
    ax.set_yticks(range(len(keitai_order)))
    ax.set_yticklabels(keitai_order, fontsize=10)
    ax.set_title(title, fontsize=12)

    for i in range(len(keitai_order)):
        for j in range(len(col_labels)):
            val = pivot_arr[i, j]
            if not np.isnan(val):
                text = fmt.format(val)
                ax.text(j, i, text, ha="center", va="center", fontsize=8.5,
                        color="white" if val > pivot_arr[~np.isnan(pivot_arr)].max() * 0.6 else "black",
                        fontweight="bold")

    plt.colorbar(im, ax=ax, label=title)

ax.set_xlabel("昼夜 × 地形")
plt.tight_layout()
plt.savefig(f"{OUT}/step1_burden_map.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step1図 保存完了")

# ==================================================================
# Step 2: 優先度マトリクス (Priority Matrix)
# 件数 × 死亡率の2軸でシナリオ分類
# ==================================================================
print("\n=== Step 2: 優先度マトリクス ===")

# Step1のburdenから主要シナリオを選択（件数30件以上）
priority = burden[burden["件数"] >= 30].copy()
priority["B死亡率_pct"] = priority["B死亡率"] * 100

# 中央値で象限分割
median_cnt  = priority["件数"].median()
median_dr   = priority["B死亡率_pct"].median()

priority["象限"] = "低件数×低死亡率"
priority.loc[(priority["件数"] >= median_cnt) & (priority["B死亡率_pct"] >= median_dr), "象限"] = "高件数×高死亡率"
priority.loc[(priority["件数"] < median_cnt) & (priority["B死亡率_pct"] >= median_dr), "象限"] = "低件数×高死亡率"
priority.loc[(priority["件数"] >= median_cnt) & (priority["B死亡率_pct"] < median_dr), "象限"] = "高件数×低死亡率"

top_priority = priority[priority["象限"] == "高件数×高死亡率"].sort_values("B死亡件数", ascending=False)
print("最優先シナリオ（高件数×高死亡率）:")
print(top_priority[["scenario","件数","B死亡件数","B死亡率_pct"]].head(8).to_string(index=False))

# 図: Step2 優先度マトリクス
fig, ax = plt.subplots(figsize=(12, 8))
ax.set_title("Step 2: シナリオ優先度マトリクス\n（横軸: 件数、縦軸: 相手B死亡率）",
             fontsize=14, fontweight="bold")

colors_map = {
    "人対車両": "#e74c3c",
    "車両相互": "#2980b9",
    "車両単独": "#27ae60",
}
markers_map = {"昼": "o", "夜": "^"}

for _, row in priority.iterrows():
    keitai = row["類型_l"]
    chiya  = row["昼夜_l"]
    color  = colors_map.get(keitai, GRAY)
    marker = markers_map.get(chiya, "s")
    size   = max(30, min(400, row["B死亡件数"] * 5))

    ax.scatter(row["件数"], row["B死亡率_pct"],
               c=color, marker=marker, s=size, alpha=0.75, edgecolors="white", linewidths=0.8)
    ax.annotate(
        row["scenario"].replace("×", "\n×"),
        (row["件数"], row["B死亡率_pct"]),
        fontsize=7, ha="center", va="bottom",
        xytext=(0, 6), textcoords="offset points"
    )

# 象限分割線
ax.axvline(median_cnt, color=GRAY, linestyle="--", alpha=0.6, linewidth=1)
ax.axhline(median_dr,  color=GRAY, linestyle="--", alpha=0.6, linewidth=1)

# 象限ラベル
ax.text(ax.get_xlim()[1]*0.98, median_dr*1.02, "優先①\n高件数×高死亡率",
        fontsize=9, color=C_GAP, ha="right", va="bottom", fontweight="bold")
ax.text(0.01*ax.get_xlim()[1], median_dr*1.02, "優先②\n低件数×高死亡率",
        fontsize=9, color=ORANGE, ha="left", va="bottom")

# 凡例
legend_elems = [
    mpatches.Patch(color=colors_map["人対車両"], label="人対車両（歩行者）"),
    mpatches.Patch(color=colors_map["車両相互"], label="車両相互"),
    mpatches.Patch(color=colors_map["車両単独"], label="車両単独"),
    plt.scatter([], [], marker="o", color=GRAY, label="昼"),
    plt.scatter([], [], marker="^", color=GRAY, label="夜"),
]
ax.legend(handles=legend_elems[:5], fontsize=9, loc="upper right")
ax.set_xlabel("事故件数", fontsize=11)
ax.set_ylabel("相手B死亡率 (%)", fontsize=11)
ax.grid(alpha=0.2)

plt.tight_layout()
plt.savefig(f"{OUT}/step2_priority_matrix.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step2図 保存完了")

# ==================================================================
# Step 3: ADASカバレッジ推定
# シナリオ別サポカー vs 非サポカーの死亡率差 + 統計検定
# ==================================================================
print("\n=== Step 3: ADASカバレッジ推定 ===")

from scipy.stats import norm as sp_norm

def two_prop_ztest(n1, x1, n2, x2):
    """2比率のz検定。(1=サポカー, 2=非サポカー)"""
    if n1 == 0 or n2 == 0:
        return np.nan, np.nan, np.nan
    p1 = x1 / n1
    p2 = x2 / n2
    p_pool = (x1 + x2) / (n1 + n2)
    if p_pool == 0 or p_pool == 1:
        return p1 - p2, np.nan, np.nan
    se = np.sqrt(p_pool * (1 - p_pool) * (1/n1 + 1/n2))
    if se == 0:
        return p1 - p2, np.nan, np.nan
    z = (p1 - p2) / se
    p_val = 2 * (1 - sp_norm.cdf(abs(z)))
    # Cohen's h
    h = 2 * np.arcsin(np.sqrt(p1)) - 2 * np.arcsin(np.sqrt(p2))
    return p1 - p2, p_val, abs(h)

adas_results = []
for keitai in keitai_order:
    for chiya in chiya_order:
        for chikei in chikei_order:
            mask = (
                (df_sap["類型_l"] == keitai) &
                (df_sap["昼夜_l"] == chiya) &
                (df_sap["地形_l"] == chikei)
            )
            sub_sap = df_sap[mask & (df_sap["is_sap"] == 1)]
            sub_non = df_sap[mask & (df_sap["is_sap"] == 0)]

            n_sap = len(sub_sap)
            n_non = len(sub_non)
            if n_sap < 20 or n_non < 20:
                continue

            x_sap = sub_sap["B死亡"].sum()
            x_non = sub_non["B死亡"].sum()
            diff, pval, cohen_h = two_prop_ztest(n_sap, x_sap, n_non, x_non)

            dr_sap = x_sap / n_sap * 100
            dr_non = x_non / n_non * 100

            adas_results.append({
                "scenario":  f"{keitai}×{chiya}×{chikei}",
                "類型_l":   keitai,
                "昼夜_l":   chiya,
                "地形_l":   chikei,
                "n_sap":    n_sap,
                "n_non":    n_non,
                "dr_sap":   dr_sap,
                "dr_non":   dr_non,
                "差(sap-non)": diff * 100,
                "p値":      pval,
                "Cohen_h":  cohen_h,
            })

adas_df = pd.DataFrame(adas_results)

# 解釈ラベル付与
# 差(sap-non) > 0 → サポカーで死亡率高 = 残存バイアス大 = そのシナリオのADASは軽症抑制中
# 差(sap-non) < 0 → サポカーで死亡率低 = ADASが致死的事故を抑制できている可能性
# ただし交絡があるため"可能性"表現にとどめる
adas_df["ADAS評価"] = adas_df["差(sap-non)"].apply(
    lambda d: "残存バイアス強（軽症を抑制済）" if d > 1.0 else
              ("残存バイアス中" if d > 0 else "死亡率差なし/逆転")
)

print("\nシナリオ別 ADAS死亡率差 (サポカー - 非サポカー):")
print(adas_df[["scenario","dr_sap","dr_non","差(sap-non)","p値","Cohen_h","ADAS評価"]]
      .sort_values("差(sap-non)", ascending=False)
      .to_string(index=False))

# 図: Step3 ADASカバレッジ
fig, ax = plt.subplots(figsize=(14, 7))
ax.set_title("Step 3: シナリオ別 ADASカバレッジ推定\n（サポカー死亡率 - 非サポカー死亡率、正=残存バイアス強）",
             fontsize=13, fontweight="bold")

adas_sorted = adas_df.sort_values("差(sap-non)", ascending=True)
colors_bar = [C_GAP if d > 0 else C_COVER for d in adas_sorted["差(sap-non)"]]
bars = ax.barh(adas_sorted["scenario"], adas_sorted["差(sap-non)"],
               color=colors_bar, edgecolor="white", height=0.7)

# p値マーク
for bar, (_, row) in zip(bars, adas_sorted.iterrows()):
    pv = row["p値"]
    xval = bar.get_width()
    sign = ""
    if not np.isnan(pv):
        if pv < 0.001: sign = "***"
        elif pv < 0.01: sign = "**"
        elif pv < 0.05: sign = "*"
    if sign:
        ax.text(xval + (0.05 if xval >= 0 else -0.05), bar.get_y() + bar.get_height()/2,
                sign, va="center", ha="left" if xval >= 0 else "right",
                fontsize=10, color=DARK, fontweight="bold")

ax.axvline(0, color=DARK, linewidth=1.2)
ax.set_xlabel("死亡率差 (サポカー - 非サポカー、%pt)", fontsize=11)
ax.set_ylabel("")
ax.tick_params(axis="y", labelsize=9)
ax.grid(axis="x", alpha=0.3)

# 注釈
ax.text(ax.get_xlim()[1]*0.95, len(adas_sorted)-0.5,
        "右（+）= 残存バイアス強\n(軽微事故をADASが抑制済)",
        fontsize=8, color=C_GAP, ha="right", va="top")
ax.text(ax.get_xlim()[0]*0.95, 0.5,
        "左（−）= 死亡率逆転\n(解釈に注意)",
        fontsize=8, color=C_COVER, ha="left", va="bottom")

plt.tight_layout()
plt.savefig(f"{OUT}/step3_adas_coverage.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step3図 保存完了")

# ==================================================================
# Step 4: 介入空白ゾーンの特定
# 優先度高（Step2）× 残存バイアス弱（Step3）= 介入が届いていない
# ==================================================================
print("\n=== Step 4: 介入空白ゾーンの特定 ===")

# Step2のburdenとStep3のadas_dfをシナリオキーでjoin
merged = burden.merge(adas_df[["scenario","dr_sap","dr_non","差(sap-non)","p値","Cohen_h","ADAS評価"]],
                      on="scenario", how="inner")
merged["B死亡率_pct"] = merged["B死亡率"] * 100

# 優先度スコア: B死亡件数（全体でのシナリオ重み）
merged["priority_score"] = merged["B死亡件数"]

# 残存バイアス強度: 差(sap-non) が大きいほど軽微事故を抑制済 → 深刻な「残り」は少ない
# 差が小さい or 負 = ADASが重篤事故を防げていない or ギャップが顕在

# 介入空白スコア: 優先度高 × 死亡率差が小さい/負
# = priority_score × (1 - 正規化した差)
max_diff = merged["差(sap-non)"].max()
min_diff = merged["差(sap-non)"].min()
merged["ギャップスコア"] = merged["priority_score"] * (
    1 - (merged["差(sap-non)"] - min_diff) / (max_diff - min_diff + 1e-9)
)

merged_sorted = merged.sort_values("ギャップスコア", ascending=False)
print("\n介入空白スコア Top10:")
print(merged_sorted[["scenario","B死亡件数","B死亡率_pct","dr_sap","dr_non","差(sap-non)","ギャップスコア"]]
      .head(10).to_string(index=False))

# 図: Step4 ギャップゾーン散布図
fig, ax = plt.subplots(figsize=(12, 8))
ax.set_title("Step 4: 介入空白ゾーンの特定\n（横軸: B死亡件数、縦軸: サポカー-非サポカー死亡率差）",
             fontsize=13, fontweight="bold")

colors_s = {"人対車両": "#e74c3c", "車両相互": "#2980b9", "車両単独": "#27ae60"}
markers_s = {"昼": "o", "夜": "^"}

for _, row in merged.iterrows():
    col = colors_s.get(row["類型_l"], GRAY)
    mk  = markers_s.get(row["昼夜_l"], "s")
    sz  = max(40, min(600, row["B死亡件数"] * 8))
    ax.scatter(row["B死亡件数"], row["差(sap-non)"],
               c=col, marker=mk, s=sz, alpha=0.8, edgecolors="white", linewidths=0.8)
    ax.annotate(
        row["scenario"].replace("×", "\n×"),
        (row["B死亡件数"], row["差(sap-non)"]),
        fontsize=7, ha="center", va="top",
        xytext=(0, -8), textcoords="offset points"
    )

# 象限ライン
ax.axhline(0, color=DARK, linewidth=1.5, linestyle="--")
cnt_median = merged["B死亡件数"].median()
ax.axvline(cnt_median, color=GRAY, linewidth=1, linestyle="--", alpha=0.5)

# 介入空白ゾーンハイライト
xlim = ax.get_xlim()
ylim = ax.get_ylim()
ax.fill_betweenx([ylim[0], 0], [cnt_median, cnt_median], [xlim[1], xlim[1]],
                  alpha=0.06, color=C_GAP)
ax.text(xlim[1]*0.98, ylim[0]*0.9,
        "介入空白ゾーン\n（死亡多×ADASで差なし）",
        fontsize=9, color=C_GAP, ha="right", va="bottom", fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.3", facecolor="#fdecea", edgecolor=C_GAP, alpha=0.9))

ax.set_xlabel("シナリオ別 B死亡件数（全体）", fontsize=11)
ax.set_ylabel("死亡率差（サポカー - 非サポカー、%pt）\n正 = 残存バイアス強 / 負 = 死亡率逆転", fontsize=10)
ax.grid(alpha=0.2)

legend_elems = [
    mpatches.Patch(color=colors_s["人対車両"], label="人対車両（歩行者）"),
    mpatches.Patch(color=colors_s["車両相互"], label="車両相互"),
    mpatches.Patch(color=colors_s["車両単独"], label="車両単独"),
    plt.scatter([], [], marker="o", color=GRAY, label="昼"),
    plt.scatter([], [], marker="^", color=GRAY, label="夜"),
]
ax.legend(handles=legend_elems, fontsize=9, loc="upper left")

plt.tight_layout()
plt.savefig(f"{OUT}/step4_gap_zone.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step4図 保存完了")

# ==================================================================
# Step 5: 介入手段マッピング（定性整理）
# ==================================================================
print("\n=== Step 5: 介入手段マッピング ===")

# 上位ギャップシナリオへの介入提案テーブル
gap_top = merged_sorted.head(6)
print("\n介入空白 Top6 + 対応策:")
for _, row in gap_top.iterrows():
    print(f"  {row['scenario']}: B死亡{row['B死亡件数']:.0f}件, 差{row['差(sap-non)']:.2f}%pt")

# 図: Step5 介入マッピング (サマリー図)
fig, axes = plt.subplots(1, 2, figsize=(18, 8))
fig.suptitle("Step 5: 介入優先度マップ ― ADASカバレッジ × 死亡負担",
             fontsize=14, fontweight="bold")

# --- 左パネル: バブルチャート（最終統合）---
ax = axes[0]
ax.set_title("(A) 介入空白ゾーンの総合マップ\n（バブルサイズ = B死亡件数）", fontsize=12)

for _, row in merged.iterrows():
    col = colors_s.get(row["類型_l"], GRAY)
    mk  = markers_s.get(row["昼夜_l"], "s")
    sz  = max(40, min(800, row["B死亡件数"] * 8))
    ax.scatter(row["B死亡率_pct"], row["差(sap-non)"],
               c=col, marker=mk, s=sz, alpha=0.8, edgecolors="white", linewidths=0.8)
    ax.annotate(
        row["scenario"].replace("×", "\n×"),
        (row["B死亡率_pct"], row["差(sap-non)"]),
        fontsize=6.5, ha="center", va="top",
        xytext=(0, -6), textcoords="offset points"
    )

ax.axhline(0, color=DARK, linewidth=1.5, linestyle="--")
xlim = ax.get_xlim()
ylim = ax.get_ylim()
dr_median = merged["B死亡率_pct"].median()
ax.axvline(dr_median, color=GRAY, linewidth=1, linestyle="--", alpha=0.5)

ax.fill_betweenx([ylim[0], 0], [dr_median, dr_median], [xlim[1], xlim[1]],
                  alpha=0.07, color=C_GAP)
ax.text(xlim[1]*0.98, ylim[0]*0.9, "最重要\n介入空白",
        fontsize=9, color=C_GAP, ha="right", va="bottom", fontweight="bold")

ax.set_xlabel("全体でのB死亡率 (%)", fontsize=11)
ax.set_ylabel("死亡率差（サポカー - 非サポカー、%pt）", fontsize=10)
ax.grid(alpha=0.2)
legend_e = [
    mpatches.Patch(color=colors_s["人対車両"], label="人対車両（歩行者）"),
    mpatches.Patch(color=colors_s["車両相互"], label="車両相互"),
    mpatches.Patch(color=colors_s["車両単独"], label="車両単独"),
    plt.scatter([], [], marker="o", color=GRAY, label="昼"),
    plt.scatter([], [], marker="^", color=GRAY, label="夜"),
]
ax.legend(handles=legend_e, fontsize=8, loc="upper left")

# --- 右パネル: 介入優先度テーブル ---
ax2 = axes[1]
ax2.axis("off")
ax2.set_title("(B) 介入優先度と対応策（上位シナリオ）", fontsize=12)

# 介入策テキスト
intervention_map = {
    "人対車両×夜×市街地人口集中": "夜間歩行者検知強化\n（赤外線+カメラフュージョン、\n低速AEB拡張）",
    "人対車両×夜×非市街地":       "無灯火・飛び出し対応\n（長距離LiDAR、\n側道横断予測モデル）",
    "人対車両×夜×市街地その他":   "交差点横断予測精度向上\n（V2X連携、\n信号フェーズ連動AEB）",
    "人対車両×昼×市街地人口集中": "低速域横断歩行者検知\n（駐車場・生活道路AEB、\n高齢歩行者速度推定）",
    "車両相互×昼×非市街地":       "高速域追突・出会い頭\n（ACC精度向上、\nカーブ先見通しレーダー）",
    "車両相互×夜×市街地人口集中": "夜間車線変更・追突\n（LCAS強化、\n後側方レーダー高精度化）",
}

table_data = []
for i, (_, row) in enumerate(gap_top.iterrows()):
    sc = row["scenario"]
    action = intervention_map.get(sc, "（要詳細分析）")
    rank = f"#{i+1}"
    table_data.append([
        rank,
        sc.replace("×", "\n×"),
        f"{row['B死亡件数']:.0f}件",
        f"{row['差(sap-non)']:+.2f}%pt",
        action
    ])

col_labels = ["優先", "シナリオ", "B死亡\n件数", "死亡率差\n(S-N)", "推奨アクション"]
table = ax2.table(
    cellText=table_data,
    colLabels=col_labels,
    cellLoc="center",
    loc="center",
    bbox=[0, 0, 1, 1]
)
table.auto_set_font_size(False)
table.set_fontsize(8)

# ヘッダー色
for j in range(len(col_labels)):
    table[(0, j)].set_facecolor(DARK)
    table[(0, j)].set_text_props(color="white", fontweight="bold")
# 優先度別色
priority_colors = ["#c0392b", "#e74c3c", "#e67e22", "#f39c12", "#27ae60", "#2980b9"]
for i, color in enumerate(priority_colors):
    for j in range(len(col_labels)):
        table[(i+1, j)].set_facecolor(color + "22")

plt.tight_layout()
plt.savefig(f"{OUT}/step5_intervention_map.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step5図 保存完了")

# ==================================================================
# 最終サマリー出力
# ==================================================================
print("\n" + "="*60)
print("=== 5ステップ分析 最終サマリー ===")
print("="*60)
print(f"\nRQ: 現行ADASがカバーできているシナリオと、まだ手が届いていないシナリオはどこか")

print("\n【発見①: 最重要介入空白シナリオ】")
top3 = merged_sorted.head(3)
for i, (_, row) in enumerate(top3.iterrows()):
    print(f"  #{i+1} {row['scenario']}")
    print(f"     B死亡件数: {row['B死亡件数']:.0f}件 / B死亡率: {row['B死亡率_pct']:.2f}%")
    print(f"     サポカー-非サポカー死亡率差: {row['差(sap-non)']:+.2f}%pt (p={row['p値']:.4f})")

print("\n【発見②: ADASが軽微事故を抑制できているシナリオ（残存バイアス強）】")
covered = merged_sorted[merged_sorted["差(sap-non)"] > 2.0].sort_values("差(sap-non)", ascending=False)
for _, row in covered.head(3).iterrows():
    print(f"  {row['scenario']}: 差 {row['差(sap-non)']:+.2f}%pt → AEB軽症抑制の証拠")

print("\n【データの限界】")
print("  ・横断面データのみ（因果推論不可、交絡残存）")
print("  ・AEB作動ログ・走行距離データなし（曝露量補正不可）")
print("  ・テレマティクスデータがあれば: AEB作動率/回避率の直接推定が可能")

# CSVエクスポート
merged_sorted.to_csv(f"{OUT}/scenario_analysis.csv", index=False, encoding="utf-8-sig")
adas_df.to_csv(f"{OUT}/adas_coverage.csv", index=False, encoding="utf-8-sig")
print(f"\n分析結果CSV: {OUT}/scenario_analysis.csv, {OUT}/adas_coverage.csv")
print("分析完了")
