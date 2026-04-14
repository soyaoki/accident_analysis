"""
2024年交通事故統計データ分析
データサイエンス（運転支援・自動運転）職 応募用
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import warnings
import matplotlib
import matplotlib.font_manager as _fm
_fm.fontManager.addfont("/home/ubuntu/.local/share/fonts/NotoSansJP.ttf")
matplotlib.rcParams["font.family"] = "Noto Sans JP"
warnings.filterwarnings("ignore")

# ===== データ読み込み =====
print("データ読み込み中...")
honhyo = pd.read_csv("/home/ubuntu/事故分析/honhyo_2024.csv", encoding="shift_jis")
hojuhyo = pd.read_csv("/home/ubuntu/事故分析/hojuhyo_2024.csv", encoding="shift_jis")
kosokuhyo = pd.read_csv("/home/ubuntu/事故分析/kosokuhyo_2024.csv", encoding="shift_jis")
print(f"本票: {len(honhyo):,}件, 補充票: {len(hojuhyo):,}件, 高速票: {len(kosokuhyo):,}件")

# ===== コードマッピング =====
sapoca_map = {1: "サポカー", 11: "非サポカー", 0: "対象外"}
jiko_naiyo_map = {1: "死亡", 2: "負傷"}
jiko_keitai_map = {1: "人対車両", 21: "車両相互", 41: "車両単独", 61: "列車"}
tenkou_map = {1: "晴", 2: "曇", 3: "雨", 4: "霧", 5: "雪"}
romen_map = {1: "乾燥", 2: "湿潤", 3: "凍結", 4: "積雪", 5: "非舗装"}
chiya_map = {11: "昼-明", 12: "昼-昼", 13: "昼-暮", 21: "夜-暮", 22: "夜-夜", 23: "夜-明"}
sonsho_map = {1: "大破", 2: "中破", 3: "小破", 4: "損壊なし", 0: "対象外"}
jinshin_map = {1: "死亡", 2: "負傷", 4: "損傷なし", 0: "対象外"}
chiku_map = {1: "昼間", 2: "昼間", 3: "昼間", 11: "昼間", 12: "昼間", 13: "昼間",
             21: "夜間", 22: "夜間", 23: "夜間"}

# 昼夜を昼間/夜間に簡略化
honhyo["昼夜区分"] = honhyo["昼夜"].map(chiku_map)

# サポカーのラベル付け（0=対象外を除く）
honhyo["サポカーA_label"] = honhyo["サポカー（当事者A）"].map(sapoca_map)
honhyo["事故内容_label"] = honhyo["事故内容"].map(jiko_naiyo_map)
honhyo["事故類型_label"] = honhyo["事故類型"].map(jiko_keitai_map)
honhyo["天候_label"] = honhyo["天候"].map(tenkou_map)
honhyo["路面_label"] = honhyo["路面状態"].map(romen_map)

# ===== 出力先 =====
import os
OUT = "/home/ubuntu/事故分析/output"
os.makedirs(OUT, exist_ok=True)

COLORS = {
    "サポカー": "#2ecc71",
    "非サポカー": "#e74c3c",
    "対象外": "#95a5a6",
}
ACCENT = "#2c3e50"

# =====================================================================
# 図1: サポカー有無別の死亡事故率
# =====================================================================
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle("図1: サポカー装備車と非装備車の事故重大度比較", fontsize=16, fontweight="bold", y=1.02)

# 当事者Aにおけるサポカーvs非サポカー
df_sap = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
cross = df_sap.groupby(["サポカーA_label", "事故内容_label"]).size().unstack(fill_value=0)
cross_pct = cross.div(cross.sum(axis=1), axis=0) * 100

ax = axes[0]
bars = cross_pct[["死亡", "負傷"]].plot(
    kind="bar", ax=ax, color=["#e74c3c", "#3498db"], edgecolor="white", width=0.6
)
ax.set_title("事故重大度の割合（当事者A）", fontsize=13)
ax.set_xlabel("")
ax.set_ylabel("割合 (%)")
ax.set_xticklabels(ax.get_xticklabels(), rotation=0, fontsize=12)
ax.legend(["死亡事故", "負傷事故"])
ax.set_ylim(0, 105)
for container in ax.containers:
    ax.bar_label(container, fmt="%.2f%%", padding=3, fontsize=10)

# 死亡率の比較（数値）
ax2 = axes[1]
death_rates = cross_pct["死亡"].sort_values(ascending=True)
colors = [COLORS.get(x, "#bdc3c7") for x in death_rates.index]
bars = ax2.barh(death_rates.index, death_rates.values, color=colors, edgecolor="white", height=0.5)
ax2.set_title("死亡事故率（%）", fontsize=13)
ax2.set_xlabel("死亡事故率 (%)")
for bar, val in zip(bars, death_rates.values):
    ax2.text(val + 0.01, bar.get_y() + bar.get_height() / 2,
             f"{val:.3f}%", va="center", fontsize=11, fontweight="bold")

# 効果量の注釈
if "サポカー" in death_rates.index and "非サポカー" in death_rates.index:
    sap_rate = death_rates["サポカー"]
    non_rate = death_rates["非サポカー"]
    reduction = (non_rate - sap_rate) / non_rate * 100
    ax2.text(0.97, 0.05, f"サポカーは非サポカーと比較し\n死亡事故率を {reduction:.1f}% 低減",
             transform=ax2.transAxes, ha="right", va="bottom",
             fontsize=10, color="#27ae60",
             bbox=dict(boxstyle="round,pad=0.4", facecolor="#eafaf1", edgecolor="#27ae60"))

plt.tight_layout()
plt.savefig(f"{OUT}/fig1_sapoca_severity.png", dpi=150, bbox_inches="tight")
plt.close()
print("図1 保存完了")

# =====================================================================
# 図2: サポカー普及率の推移 & 事故類型別の分布
# =====================================================================
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
fig.suptitle("図2: サポカーの事故類型別分析", fontsize=16, fontweight="bold")

# 事故類型×サポカー
df2 = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
cross2 = df2.groupby(["事故類型_label", "サポカーA_label"]).size().unstack(fill_value=0)
cross2_pct = cross2.div(cross2.sum(axis=1), axis=0) * 100

ax = axes[0]
cross2_pct.plot(kind="bar", ax=ax, color=[COLORS["サポカー"], COLORS["非サポカー"]],
                edgecolor="white", width=0.7)
ax.set_title("事故類型別 サポカー混在率", fontsize=13)
ax.set_xlabel("")
ax.set_ylabel("割合 (%)")
ax.set_xticklabels(ax.get_xticklabels(), rotation=15, ha="right")
ax.legend(["サポカー", "非サポカー"])

# 事故類型別 サポカー死亡率
ax2 = axes[1]
result = []
for keitai in ["人対車両", "車両相互", "車両単独"]:
    for sap in [1, 11]:
        sub = honhyo[(honhyo["事故類型_label"] == keitai) & (honhyo["サポカー（当事者A）"] == sap)]
        if len(sub) > 0:
            dr = (sub["事故内容"] == 1).mean() * 100
            result.append({"類型": keitai, "種別": sapoca_map[sap], "死亡率": dr, "件数": len(sub)})

rdf = pd.DataFrame(result)
for sap_type, color in [("サポカー", COLORS["サポカー"]), ("非サポカー", COLORS["非サポカー"])]:
    sub = rdf[rdf["種別"] == sap_type]
    ax2.bar(sub["類型"], sub["死亡率"], label=sap_type, color=color, alpha=0.85,
            width=0.35, align="center",
            **{"left" if sap_type == "非サポカー" else "": 0} if False else {})

# グループ棒グラフ
x = np.arange(len(["人対車両", "車両相互", "車両単独"]))
width = 0.35
ax2.cla()
for i, (sap_type, color) in enumerate([("サポカー", COLORS["サポカー"]), ("非サポカー", COLORS["非サポカー"])]):
    sub = rdf[rdf["種別"] == sap_type].set_index("類型")
    vals = [sub.loc[k, "死亡率"] if k in sub.index else 0 for k in ["人対車両", "車両相互", "車両単独"]]
    bars = ax2.bar(x + (i - 0.5) * width, vals, width, label=sap_type, color=color, edgecolor="white")
    for bar, v in zip(bars, vals):
        ax2.text(bar.get_x() + bar.get_width() / 2, v + 0.01,
                 f"{v:.2f}%", ha="center", va="bottom", fontsize=9)

ax2.set_xticks(x)
ax2.set_xticklabels(["人対車両", "車両相互", "車両単独"])
ax2.set_title("事故類型別 死亡事故率（当事者A）", fontsize=13)
ax2.set_ylabel("死亡事故率 (%)")
ax2.legend()

plt.tight_layout()
plt.savefig(f"{OUT}/fig2_sapoca_by_type.png", dpi=150, bbox_inches="tight")
plt.close()
print("図2 保存完了")

# =====================================================================
# 図3: サポカーが苦手な条件の特定（環境条件 × 死亡率）
# =====================================================================
fig, axes = plt.subplots(2, 2, figsize=(15, 12))
fig.suptitle("図3: サポカー装備車の事故死亡率 ― 環境条件別ヒートマップ",
             fontsize=16, fontweight="bold")

def plot_condition_heatmap(ax, col, label_map, title, sap_filter=1):
    df_f = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
    df_f["cond"] = df_f[col].map(label_map)
    df_f = df_f.dropna(subset=["cond"])
    grp = df_f.groupby(["cond", "サポカーA_label"])["事故内容"]
    result = pd.DataFrame({
        "死亡率(%)": grp.agg(lambda x: (x == 1).mean() * 100),
        "件数": grp.count()
    }).reset_index()
    pivot = result.pivot(index="cond", columns="サポカーA_label", values="死亡率(%)")
    pivot = pivot.dropna()
    if "サポカー" in pivot.columns and "非サポカー" in pivot.columns:
        pivot["差分\n(非-サポ)"] = pivot["非サポカー"] - pivot["サポカー"]
    im = ax.imshow(pivot.values, cmap="RdYlGn_r", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)))
    ax.set_xticklabels(pivot.columns, fontsize=10)
    ax.set_yticks(range(len(pivot.index)))
    ax.set_yticklabels(pivot.index, fontsize=10)
    ax.set_title(title, fontsize=12)
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            val = pivot.values[i, j]
            ax.text(j, i, f"{val:.2f}%", ha="center", va="center",
                    fontsize=9, fontweight="bold",
                    color="white" if val > pivot.values.max() * 0.6 else "black")
    plt.colorbar(im, ax=ax, label="死亡事故率(%)")

plot_condition_heatmap(axes[0, 0], "天候", tenkou_map, "天候別 死亡事故率")
plot_condition_heatmap(axes[0, 1], "路面状態", romen_map, "路面状態別 死亡事故率")
plot_condition_heatmap(axes[1, 0], "昼夜", chiya_map, "時間帯別 死亡事故率")

# 速度規制 × サポカー
ax = axes[1, 1]
df_spd = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11]) &
                honhyo["速度規制（指定のみ）（当事者A）"].between(30, 100)].copy()
df_spd["速度規制"] = df_spd["速度規制（指定のみ）（当事者A）"].astype(str) + "km/h"
result_spd = (df_spd.groupby(["速度規制", "サポカーA_label"])["事故内容"]
              .agg(lambda x: (x == 1).mean() * 100).reset_index())
result_spd.columns = ["速度規制", "サポカーA_label", "死亡率(%)"]
pivot_spd = result_spd.pivot(index="速度規制", columns="サポカーA_label", values="死亡率(%)")
speed_order = [f"{s}km/h" for s in sorted(
    df_spd["速度規制（指定のみ）（当事者A）"].unique())]
pivot_spd = pivot_spd.reindex([s for s in speed_order if s in pivot_spd.index])
im2 = ax.imshow(pivot_spd.values, cmap="RdYlGn_r", aspect="auto")
ax.set_xticks(range(len(pivot_spd.columns)))
ax.set_xticklabels(pivot_spd.columns, fontsize=10)
ax.set_yticks(range(len(pivot_spd.index)))
ax.set_yticklabels(pivot_spd.index, fontsize=10)
ax.set_title("速度規制別 死亡事故率", fontsize=12)
for i in range(len(pivot_spd.index)):
    for j in range(len(pivot_spd.columns)):
        val = pivot_spd.values[i, j]
        if not np.isnan(val):
            ax.text(j, i, f"{val:.2f}%", ha="center", va="center",
                    fontsize=9, fontweight="bold",
                    color="white" if val > np.nanmax(pivot_spd.values) * 0.6 else "black")
plt.colorbar(im2, ax=ax, label="死亡事故率(%)")

plt.tight_layout()
plt.savefig(f"{OUT}/fig3_sapoca_conditions.png", dpi=150, bbox_inches="tight")
plt.close()
print("図3 保存完了")

# =====================================================================
# 図4: 時間帯・曜日の事故パターン（予防安全の機会マップ）
# =====================================================================
fig, axes = plt.subplots(1, 2, figsize=(15, 6))
fig.suptitle("図4: 事故発生の時間帯・曜日パターン", fontsize=16, fontweight="bold")

# 時間帯別事故件数
ax = axes[0]
hour_total = honhyo.groupby("発生日時　　時").size()
hour_fatal = honhyo[honhyo["事故内容"] == 1].groupby("発生日時　　時").size()
hour_fatal_rate = (hour_fatal / hour_total * 100).fillna(0)

ax2_twin = ax.twinx()
ax.bar(hour_total.index, hour_total.values, color="#3498db", alpha=0.6, label="総事故件数")
ax2_twin.plot(hour_fatal_rate.index, hour_fatal_rate.values, color="#e74c3c",
              linewidth=2.5, marker="o", markersize=5, label="死亡事故率(%)")
ax.set_xlabel("発生時刻（時）")
ax.set_ylabel("事故件数", color="#3498db")
ax2_twin.set_ylabel("死亡事故率 (%)", color="#e74c3c")
ax.set_title("時間帯別 事故件数と死亡事故率", fontsize=13)
ax.set_xticks(range(0, 24, 2))
lines1, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2_twin.get_legend_handles_labels()
ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left")

# 曜日×時間帯ヒートマップ
ax3 = axes[1]
youbi_map = {1: "日", 2: "月", 3: "火", 4: "水", 5: "木", 6: "金", 7: "土"}
honhyo["曜日_label"] = honhyo["曜日(発生年月日)"].map(youbi_map)
pivot_time = honhyo.groupby(["曜日_label", "発生日時　　時"]).size().unstack(fill_value=0)
youbi_order = ["月", "火", "水", "木", "金", "土", "日"]
pivot_time = pivot_time.reindex([d for d in youbi_order if d in pivot_time.index])

im = ax3.imshow(pivot_time.values, cmap="YlOrRd", aspect="auto")
ax3.set_xticks(range(24))
ax3.set_xticklabels(range(24), fontsize=8)
ax3.set_yticks(range(len(pivot_time.index)))
ax3.set_yticklabels(pivot_time.index)
ax3.set_xlabel("時刻（時）")
ax3.set_title("曜日×時間帯 事故件数ヒートマップ", fontsize=13)
plt.colorbar(im, ax=ax3, label="事故件数")

plt.tight_layout()
plt.savefig(f"{OUT}/fig4_time_pattern.png", dpi=150, bbox_inches="tight")
plt.close()
print("図4 保存完了")

# =====================================================================
# 図5: サポカー普及率と効果の総合サマリー
# =====================================================================
fig, axes = plt.subplots(2, 2, figsize=(15, 11))
fig.suptitle("図5: サポカー効果の総合分析 ― データドリブン安全技術評価",
             fontsize=15, fontweight="bold")

# (1) サポカー装備率の推移（月別）
ax = axes[0, 0]
df_month = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
df_month["月"] = df_month["発生日時　　月"].astype(int)
month_sap = df_month.groupby("月")["サポカーA_label"].value_counts().unstack(fill_value=0)
month_sap_pct = month_sap.div(month_sap.sum(axis=1), axis=0) * 100
if "サポカー" in month_sap_pct.columns:
    ax.plot(month_sap_pct.index, month_sap_pct["サポカー"], color=COLORS["サポカー"],
            marker="o", linewidth=2.5, markersize=7)
    ax.fill_between(month_sap_pct.index, month_sap_pct["サポカー"], alpha=0.2, color=COLORS["サポカー"])
ax.set_title("月別 事故関与車両中のサポカー割合", fontsize=12)
ax.set_xlabel("月")
ax.set_ylabel("サポカー割合 (%)")
ax.set_xticks(range(1, 13))

# (2) 年齢別サポカー搭乗率と死亡事故率
ax = axes[0, 1]
df_age = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11]) &
                honhyo["年齢（当事者A）"].between(18, 90)].copy()
df_age["年代"] = (df_age["年齢（当事者A）"] // 10 * 10).astype(int)
age_sap = df_age.groupby("年代")["サポカーA_label"].value_counts().unstack(fill_value=0)
age_sap_pct = age_sap.div(age_sap.sum(axis=1), axis=0) * 100
age_fatal = df_age.groupby("年代")["事故内容"].agg(lambda x: (x == 1).mean() * 100)

ax2t = ax.twinx()
if "サポカー" in age_sap_pct.columns:
    ax.bar(age_sap_pct.index, age_sap_pct["サポカー"], width=7, color=COLORS["サポカー"],
           alpha=0.6, label="サポカー割合(%)")
ax2t.plot(age_fatal.index, age_fatal.values, color="#e74c3c",
          marker="D", linewidth=2.5, markersize=6, label="死亡事故率(%)")
ax.set_xlabel("年代")
ax.set_ylabel("サポカー装備率 (%)", color=COLORS["サポカー"])
ax2t.set_ylabel("死亡事故率 (%)", color="#e74c3c")
ax.set_title("年代別 サポカー装備率と死亡事故率", fontsize=12)
ax.set_xticks(age_sap_pct.index)
ax.set_xticklabels([f"{a}代" for a in age_sap_pct.index])
lines1, labels1 = ax.get_legend_handles_labels()
lines2, labels2 = ax2t.get_legend_handles_labels()
ax.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=9)

# (3) エアバッグ × サポカー × 人身損傷
ax = axes[1, 0]
airbag_map = {1: "あり", 2: "なし", 0: "不明"}
df_ab = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
df_ab["エアバッグ"] = df_ab["エアバッグの装備（当事者A）"].map(airbag_map)
df_ab = df_ab[df_ab["エアバッグ"].isin(["あり", "なし"])]
cross_ab = (df_ab.groupby(["サポカーA_label", "エアバッグ"])["事故内容"]
            .agg(lambda x: (x == 1).mean() * 100).reset_index())
cross_ab.columns = ["サポカーA_label", "エアバッグ", "死亡率(%)"]
x_labels = ["サポカー\n(エアバッグあり)", "サポカー\n(エアバッグなし)",
             "非サポカー\n(エアバッグあり)", "非サポカー\n(エアバッグなし)"]
colors_list = [COLORS["サポカー"], "#82e0aa", COLORS["非サポカー"], "#f1948a"]
vals = []
for sap in ["サポカー", "非サポカー"]:
    for ab in ["あり", "なし"]:
        sub = cross_ab[(cross_ab["サポカーA_label"] == sap) & (cross_ab["エアバッグ"] == ab)]
        vals.append(sub["死亡率(%)"].values[0] if len(sub) > 0 else 0)
bars = ax.bar(x_labels, vals, color=colors_list, edgecolor="white", width=0.6)
for bar, v in zip(bars, vals):
    ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01,
            f"{v:.3f}%", ha="center", va="bottom", fontsize=10, fontweight="bold")
ax.set_title("サポカー × エアバッグ装備 別 死亡事故率", fontsize=12)
ax.set_ylabel("死亡事故率 (%)")

# (4) インサイトサマリーテキスト
ax = axes[1, 1]
ax.axis("off")

# 主要指標の計算
df_sap_only = honhyo[honhyo["サポカー（当事者A）"] == 1]
df_non_sap = honhyo[honhyo["サポカー（当事者A）"] == 11]
sap_death_rate = (df_sap_only["事故内容"] == 1).mean() * 100
non_death_rate = (df_non_sap["事故内容"] == 1).mean() * 100
reduction_pct = (non_death_rate - sap_death_rate) / non_death_rate * 100
sap_share = len(df_sap_only) / (len(df_sap_only) + len(df_non_sap)) * 100

# 夜間のサポカー効果
night_sap = honhyo[(honhyo["サポカー（当事者A）"] == 1) & (honhyo["昼夜区分"] == "夜間")]
night_non = honhyo[(honhyo["サポカー（当事者A）"] == 11) & (honhyo["昼夜区分"] == "夜間")]
night_sap_dr = (night_sap["事故内容"] == 1).mean() * 100
night_non_dr = (night_non["事故内容"] == 1).mean() * 100

# 雨天のサポカー効果
rain_sap = honhyo[(honhyo["サポカー（当事者A）"] == 1) & (honhyo["天候"] == 3)]
rain_non = honhyo[(honhyo["サポカー（当事者A）"] == 11) & (honhyo["天候"] == 3)]
rain_sap_dr = (rain_sap["事故内容"] == 1).mean() * 100 if len(rain_sap) > 0 else 0
rain_non_dr = (rain_non["事故内容"] == 1).mean() * 100 if len(rain_non) > 0 else 0

summary_text = f"""
【キーファインディング】

■ サポカー全体効果
  死亡事故率 サポカー: {sap_death_rate:.3f}%
             非サポカー: {non_death_rate:.3f}%
  → 死亡事故率 {reduction_pct:.1f}% 低減
  事故関与車両中のサポカー割合: {sap_share:.1f}%

■ 夜間における効果
  サポカー: {night_sap_dr:.3f}%
  非サポカー: {night_non_dr:.3f}%
  → 夜間はサポカー効果が{"縮小" if (night_non_dr - night_sap_dr) < (non_death_rate - sap_death_rate) else "拡大"}する傾向

■ 雨天における効果
  サポカー: {rain_sap_dr:.3f}%
  非サポカー: {rain_non_dr:.3f}%

■ 分析対象: 2024年 全国交通事故
  総件数: {len(honhyo):,}件
  (警察庁交通事故統計オープンデータ)
"""

ax.text(0.05, 0.95, summary_text, transform=ax.transAxes,
        fontsize=10, va="top", ha="left",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#f8f9fa", edgecolor="#2c3e50", linewidth=1.5),
        fontfamily="monospace")
ax.set_title("分析サマリー", fontsize=12)

plt.tight_layout()
plt.savefig(f"{OUT}/fig5_comprehensive.png", dpi=150, bbox_inches="tight")
plt.close()
print("図5 保存完了")

# =====================================================================
# 図6: 地域別サポカー装備率マップ（都道府県）
# =====================================================================
fig, ax = plt.subplots(figsize=(14, 7))

pref_map_partial = {
    10: "北海道", 20: "青森", 21: "岩手", 22: "宮城", 23: "秋田", 24: "山形", 25: "福島",
    30: "東京", 40: "茨城", 41: "栃木", 42: "群馬", 43: "埼玉", 44: "千葉", 45: "神奈川",
    46: "新潟", 47: "山梨", 48: "長野", 49: "静岡", 50: "富山", 51: "石川", 52: "福井",
    53: "岐阜", 54: "愛知", 55: "三重", 60: "滋賀", 61: "京都", 62: "大阪", 63: "兵庫",
    64: "奈良", 65: "和歌山", 70: "鳥取", 71: "島根", 72: "岡山", 73: "広島", 74: "山口",
    80: "徳島", 81: "香川", 82: "愛媛", 83: "高知",
    90: "福岡", 91: "佐賀", 92: "長崎", 93: "熊本", 94: "大分", 95: "宮崎", 96: "鹿児島", 97: "沖縄"
}

df_pref = honhyo[honhyo["サポカー（当事者A）"].isin([1, 11])].copy()
df_pref["都道府県"] = df_pref["都道府県コード"].map(pref_map_partial)
pref_stats = df_pref.groupby("都道府県").agg(
    サポカー件数=("サポカーA_label", lambda x: (x == "サポカー").sum()),
    総件数=("サポカーA_label", "count"),
    死亡件数=("事故内容", lambda x: (x == 1).sum())
)
pref_stats["サポカー率(%)"] = pref_stats["サポカー件数"] / pref_stats["総件数"] * 100
pref_stats["死亡率(%)"] = pref_stats["死亡件数"] / pref_stats["総件数"] * 100
pref_stats = pref_stats.sort_values("サポカー率(%)", ascending=True).dropna()

colors = plt.cm.RdYlGn(np.linspace(0.2, 0.9, len(pref_stats)))
bars = ax.barh(pref_stats.index, pref_stats["サポカー率(%)"], color=colors, edgecolor="white")
ax.set_xlabel("サポカー装備率 (%)")
ax.set_title("都道府県別 事故関与車両のサポカー装備率（2024年）", fontsize=14, fontweight="bold")
ax.axvline(pref_stats["サポカー率(%)"].mean(), color="#e74c3c", linestyle="--",
           linewidth=1.5, label=f"全国平均: {pref_stats['サポカー率(%)'].mean():.1f}%")
ax.legend()

plt.tight_layout()
plt.savefig(f"{OUT}/fig6_prefecture_sapoca.png", dpi=150, bbox_inches="tight")
plt.close()
print("図6 保存完了")

print(f"\n✓ 全図表を {OUT} に保存しました")
print("\n===== 主要指標 =====")
df_sap_only = honhyo[honhyo["サポカー（当事者A）"] == 1]
df_non_sap = honhyo[honhyo["サポカー（当事者A）"] == 11]
sap_dr = (df_sap_only["事故内容"] == 1).mean() * 100
non_dr = (df_non_sap["事故内容"] == 1).mean() * 100
print(f"サポカー死亡事故率: {sap_dr:.3f}%")
print(f"非サポカー死亡事故率: {non_dr:.3f}%")
print(f"死亡事故率低減効果: {(non_dr - sap_dr) / non_dr * 100:.1f}%")
print(f"事故中サポカー占有率: {len(df_sap_only) / (len(df_sap_only) + len(df_non_sap)) * 100:.1f}%")
