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
honhyo  = pd.read_csv("data/2024/honhyo_2024.csv", encoding="shift_jis")
hojuhyo = pd.read_csv("data/2024/hojuhyo_2024.csv", encoding="shift_jis")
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
# Step 3: シナリオ別死亡率パターン（記述統計）
# サポカー vs 非サポカーの死亡率差を記述する
# ※ この差の解釈には限界がある：
#   「差が正」 = 残存バイアス仮説と整合するが、交絡・走行環境の差でも生じる
#   「差がゼロ」= AEBが機能していないとも、AEBが重篤も防いでいるとも解釈できる
#   横断面データからはADASカバレッジを直接測ることはできない
# ==================================================================
print("\n=== Step 3: シナリオ別死亡率パターン（記述） ===")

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

print("\nシナリオ別 サポカー/非サポカー死亡率（記述）:")
print(adas_df[["scenario","n_sap","n_non","dr_sap","dr_non","差(sap-non)","p値","Cohen_h"]]
      .sort_values("差(sap-non)", ascending=False)
      .to_string(index=False))

# 図: Step3 シナリオ別死亡率パターン
fig, ax = plt.subplots(figsize=(14, 7))
ax.set_title("Step 3: シナリオ別 サポカーと非サポカーの死亡率差（記述統計）\n"
             "※ この差からADASカバレッジを直接読むことはできない（横断面データの限界）",
             fontsize=12, fontweight="bold")

adas_sorted = adas_df.sort_values("差(sap-non)", ascending=True)
# 差の大きさに応じた色（解釈ではなく大きさの可視化）
colors_bar = [DARK if abs(d) < 0.5 else (C_GAP if d > 0 else C_COVER)
              for d in adas_sorted["差(sap-non)"]]
bars = ax.barh(adas_sorted["scenario"], adas_sorted["差(sap-non)"],
               color=colors_bar, edgecolor="white", height=0.7, alpha=0.8)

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
ax.set_xlabel("死亡率差 (サポカー - 非サポカー、%pt)\n"
              "正 = サポカーの死亡率が高い / 負 = サポカーの死亡率が低い", fontsize=10)
ax.set_ylabel("")
ax.tick_params(axis="y", labelsize=9)
ax.grid(axis="x", alpha=0.3)

# 注釈（解釈の限界を明示）
ax.text(0.99, 0.98,
        "【解釈の限界】\n"
        "差が正 ← 残存バイアス仮説と整合するが交絡でも生じる\n"
        "差がゼロ ← AEB不作動とも、AEBが完全に防いでいるとも読める\n"
        "このデータ単独でADASカバレッジは測定できない",
        transform=ax.transAxes, fontsize=7.5, va="top", ha="right",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#fff3cd",
                  edgecolor=ORANGE, alpha=0.9))

plt.tight_layout()
plt.savefig(f"{OUT}/step3_death_rate_pattern.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step3図 保存完了")

# ==================================================================
# Step 4: 優先介入シナリオの特定（死亡負担ベース）
# Step1・2 の負担分析の結果を整理する
# ADASカバレッジとの掛け合わせはしない（横断面データでは測定不可）
# ==================================================================
print("\n=== Step 4: 優先介入シナリオ（死亡負担ベース） ===")

# Step2 の burden データを死亡負担順に整理
# 指標: B死亡件数（絶対数）と B死亡率（致死性）
burden_sorted = burden[burden["件数"] >= 30].copy()
burden_sorted["B死亡率_pct"] = burden_sorted["B死亡率"] * 100
burden_sorted = burden_sorted.sort_values("B死亡件数", ascending=False)

print("\n優先介入シナリオ（B死亡件数順）:")
print(burden_sorted[["scenario","件数","B死亡件数","B死亡率_pct"]]
      .head(10).to_string(index=False))

# Step3 の死亡率差を参考情報として結合（解釈ラベルなし）
merged = burden_sorted.merge(
    adas_df[["scenario","dr_sap","dr_non","差(sap-non)","p値","Cohen_h"]],
    on="scenario", how="left"
)
merged_sorted = merged.copy()  # 後続コードの互換性のため

# 図: Step4 優先介入シナリオ（水平バーチャート）
colors_s = {"人対車両": "#e74c3c", "車両相互": "#2980b9", "車両単独": "#27ae60"}

top_n = burden_sorted.head(8)

fig, axes = plt.subplots(1, 2, figsize=(16, 7))
fig.suptitle("Step 4: 優先介入シナリオ（死亡負担ベース）",
             fontsize=14, fontweight="bold")

# 左: B死亡件数
ax = axes[0]
bar_colors = [colors_s.get(r["類型_l"], GRAY) for _, r in top_n.iterrows()]
bars = ax.barh(top_n["scenario"][::-1], top_n["B死亡件数"][::-1],
               color=bar_colors[::-1], edgecolor="white", height=0.7)
for bar, val in zip(bars, top_n["B死亡件数"][::-1]):
    ax.text(bar.get_width() + 3, bar.get_y() + bar.get_height()/2,
            f"{val:.0f}件", va="center", fontsize=9, fontweight="bold")
ax.set_title("(A) B死亡件数（絶対数）", fontsize=12)
ax.set_xlabel("相手B死亡件数（全体）", fontsize=10)
ax.grid(axis="x", alpha=0.3)
ax.set_xlim(0, top_n["B死亡件数"].max() * 1.2)

# 右: B死亡率
ax2 = axes[1]
bars2 = ax2.barh(top_n["scenario"][::-1], top_n["B死亡率_pct"][::-1],
                 color=bar_colors[::-1], edgecolor="white", height=0.7, alpha=0.8)
for bar, val in zip(bars2, top_n["B死亡率_pct"][::-1]):
    ax2.text(bar.get_width() + 0.05, bar.get_y() + bar.get_height()/2,
             f"{val:.2f}%", va="center", fontsize=9)
ax2.set_title("(B) B死亡率（致死性）", fontsize=12)
ax2.set_xlabel("相手B死亡率（%）", fontsize=10)
ax2.grid(axis="x", alpha=0.3)

legend_e = [mpatches.Patch(color=colors_s[k], label=k) for k in colors_s]
axes[0].legend(handles=legend_e, fontsize=8, loc="lower right")

plt.tight_layout()
plt.savefig(f"{OUT}/step4_priority_scenarios.png", dpi=150, bbox_inches="tight")
plt.close()
print("Step4図 保存完了")

# ==================================================================
# Step 5: 介入手段マッピング（定性整理）
# 死亡負担 Top シナリオへの対応策
# ==================================================================
print("\n=== Step 5: 介入手段マッピング ===")

priority_top6 = burden_sorted.head(6)
print("\n優先介入 Top6 + 対応策:")
for _, row in priority_top6.iterrows():
    print(f"  {row['scenario']}: B死亡{row['B死亡件数']:.0f}件 / B死亡率{row['B死亡率_pct']:.2f}%")

# 介入策テキスト（死亡負担ベースで選定）
intervention_map = {
    "人対車両×夜×市街地人口集中": "夜間歩行者検知強化\n（赤外線+カメラフュージョン、\n横断速度予測モデル）",
    "車両相互×昼×非市街地":       "高速域AEB精度向上\n（カーブ先見通しレーダー、\nACC制御改善）",
    "人対車両×夜×市街地その他":   "交差点横断予測強化\n（V2X連携、\n信号フェーズ連動AEB）",
    "車両相互×昼×市街地人口集中": "都市部追突・出会い頭対策\n（低速AEB範囲拡張、\n交差点センシング）",
    "人対車両×夜×非市街地":       "郊外夜間歩行者対応\n（長距離LiDAR、\n側道横断予測）",
    "人対車両×昼×市街地人口集中": "市街地歩行者保護\n（低速域横断検知、\n高齢歩行者速度推定）",
}

# 図: Step5 介入マッピング
fig, axes = plt.subplots(1, 2, figsize=(18, 8))
fig.suptitle("Step 5: 優先介入シナリオへの対応策マッピング\n（優先度 = 死亡負担による、ADASカバレッジは別途測定が必要）",
             fontsize=13, fontweight="bold")

# 左パネル: 件数×死亡率バブルチャート
ax = axes[0]
ax.set_title("(A) 件数 × 死亡率 マトリクス\n（バブルサイズ = B死亡件数）", fontsize=12)

markers_map = {"昼": "o", "夜": "^"}
for _, row in burden_sorted[burden_sorted["件数"] >= 30].iterrows():
    col = colors_s.get(row["類型_l"], GRAY)
    mk  = markers_map.get(row["昼夜_l"], "s")
    sz  = max(30, min(700, row["B死亡件数"] * 6))
    ax.scatter(row["件数"], row["B死亡率_pct"],
               c=col, marker=mk, s=sz, alpha=0.75, edgecolors="white", linewidths=0.8)
    ax.annotate(
        row["scenario"].replace("×", "\n×"),
        (row["件数"], row["B死亡率_pct"]),
        fontsize=6.5, ha="center", va="bottom",
        xytext=(0, 5), textcoords="offset points"
    )

ax.set_xlabel("事故件数（対数スケール）", fontsize=10)
ax.set_ylabel("B死亡率 (%)", fontsize=10)
ax.set_xscale("log")
ax.grid(alpha=0.2)
legend_e = [mpatches.Patch(color=colors_s[k], label=k) for k in colors_s] + \
           [plt.scatter([], [], marker="o", color=GRAY, label="昼"),
            plt.scatter([], [], marker="^", color=GRAY, label="夜")]
ax.legend(handles=legend_e, fontsize=8, loc="upper right")

# 右パネル: 介入テーブル
ax2 = axes[1]
ax2.axis("off")
ax2.set_title("(B) 優先介入シナリオと推奨アクション\n（B死亡件数順）", fontsize=12)

table_data = []
for i, (_, row) in enumerate(priority_top6.iterrows()):
    sc = row["scenario"]
    action = intervention_map.get(sc, "（要詳細分析）")
    table_data.append([
        f"#{i+1}",
        sc.replace("×", "\n×"),
        f"{row['B死亡件数']:.0f}件",
        f"{row['B死亡率_pct']:.2f}%",
        action
    ])

col_labels = ["優先", "シナリオ", "B死亡\n件数", "B死亡率", "推奨アクション\n（死亡負担ベース）"]
table = ax2.table(
    cellText=table_data,
    colLabels=col_labels,
    cellLoc="center",
    loc="center",
    bbox=[0, 0, 1, 1]
)
table.auto_set_font_size(False)
table.set_fontsize(8)

for j in range(len(col_labels)):
    table[(0, j)].set_facecolor(DARK)
    table[(0, j)].set_text_props(color="white", fontweight="bold")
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
print(f"\nRQ: どのシナリオに死亡負担が集中しているか（このデータで答えられる問い）")

print("\n【発見: 死亡負担の集中シナリオ（B死亡件数順）】")
for i, (_, row) in enumerate(priority_top6.iterrows()):
    print(f"  #{i+1} {row['scenario']}")
    print(f"     B死亡件数: {row['B死亡件数']:.0f}件 / B死亡率: {row['B死亡率_pct']:.2f}%")

print("\n【Step3 参考: サポカーと非サポカーの死亡率差（解釈に注意）】")
for _, row in adas_df.sort_values("差(sap-non)", ascending=False).head(5).iterrows():
    print(f"  {row['scenario']}: 差 {row['差(sap-non)']:+.2f}%pt (p={row['p値']:.3f})")

print("\n【このデータの限界】")
print("  ・「防いだ事故」は統計に存在しない → ADASカバレッジは横断面データでは測定不可")
print("  ・差が正 = 残存バイアス仮説と整合するが、交絡でも生じる")
print("  ・差がゼロ = AEB不作動とも、AEBが完全に防いでいるとも読める")
print("\n【今後の展望（実務提案）】")
print("  ・AEB作動ログ × シナリオのクロス集計 → AEB作動率/回避率の直接測定が可能")
print("  ・テレマティクスデータ + 事故統計のリンケージ → RQに正面から答えられる")

# CSVエクスポート
merged_sorted.to_csv(f"{OUT}/scenario_analysis.csv", index=False, encoding="utf-8-sig")
adas_df.to_csv(f"{OUT}/adas_coverage.csv", index=False, encoding="utf-8-sig")
print(f"\n分析結果CSV: {OUT}/scenario_analysis.csv, {OUT}/adas_coverage.csv")
print("分析完了")
