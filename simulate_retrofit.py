import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
import os

FONT_PATH = "/home/ubuntu/.local/share/fonts/NotoSansJP.ttf"
if os.path.exists(FONT_PATH):
    fm.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.family"] = "Noto Sans JP"

OUT_DIR = "accident_analysis/output"

df24 = pd.read_csv("accident_analysis/data/2024/honhyo_2024.csv", encoding="shift_jis")

# サポカーフラグあり（対象外除く）
df = df24[df24["サポカー（当事者A）"].isin([1, 11])].copy()
df["B死亡"] = (df["人身損傷程度（当事者B）"] == 1).astype(int)
df["is_sapoca"] = (df["サポカー（当事者A）"] == 1)

# シナリオ定義
df["昼夜区分"] = df["昼夜"].apply(lambda x: "夜間" if x in [21, 22, 23] else "昼間")
df["類型"] = df["事故類型"].apply(
    lambda x: "人対車両" if x == 1
    else ("車両相互" if 21 <= x <= 29 else
          ("車両単独" if 41 <= x <= 46 else "その他"))
)
df["速度区分"] = df["速度規制（指定のみ）（当事者A）"].apply(
    lambda x: "低速(≤40)" if x in [1,2,3]
    else ("中速(50-60)" if x in [4,5]
          else ("高速(≥70)" if x in [6,7,8,11,12] else "規制なし"))
)

df["シナリオ"] = df["類型"] + "×" + df["昼夜区分"] + "×" + df["速度区分"]

# シナリオ別・サポカー別の件数と死亡数
result = []
for scenario, grp in df.groupby("シナリオ"):
    sap = grp[grp["is_sapoca"]]
    non = grp[~grp["is_sapoca"]]
    if len(sap) < 10 or len(non) < 30:
        continue
    sap_rate = sap["B死亡"].mean()
    non_rate = non["B死亡"].mean()
    non_deaths = non["B死亡"].sum()
    non_count = len(non)

    # 非サポカーがサポカーの死亡率になった場合の削減数
    reduction = max(0, (non_rate - sap_rate) * non_count)

    result.append({
        "シナリオ": scenario,
        "非サポカー件数": non_count,
        "非サポカー死亡数": non_deaths,
        "非サポカー死亡率": non_rate * 100,
        "サポカー件数": len(sap),
        "サポカー死亡率": sap_rate * 100,
        "死亡率差(non-sap)": (non_rate - sap_rate) * 100,
        "削減可能数(推計)": reduction,
    })

rdf = pd.DataFrame(result).sort_values("削減可能数(推計)", ascending=False)

print("=== シナリオ別レトロフィット効果推計 ===")
print(rdf[["シナリオ","非サポカー死亡数","非サポカー死亡率","サポカー死亡率","死亡率差(non-sap)","削減可能数(推計)"]].to_string(index=False))
print()

total_reduction = rdf["削減可能数(推計)"].sum()
current_deaths = 2598
target_deaths = 2784 // 2  # 1392
gap = current_deaths - target_deaths  # 1206

print(f"現在の死亡件数: {current_deaths}")
print(f"2030年目標: {target_deaths}")
print(f"必要削減数: {gap}")
print(f"レトロフィット全適用での推計削減数: {total_reduction:.0f}")
print(f"目標ギャップに対するカバー率: {total_reduction/gap*100:.1f}%")

# ============================================================
# 図：シナリオ別削減可能数（上位のみ）
# ============================================================
top = rdf[rdf["削減可能数(推計)"] > 0].head(12)

fig, ax = plt.subplots(figsize=(13, 7), facecolor="#f8f9fa")
ax.grid(axis="x", linestyle="--", alpha=0.5, zorder=0)

colors = []
for _, row in top.iterrows():
    if "人対車両" in row["シナリオ"]: colors.append("#e74c3c")
    elif "車両単独" in row["シナリオ"]: colors.append("#3498db")
    else: colors.append("#2ecc71")

bars = ax.barh(top["シナリオ"], top["削減可能数(推計)"], color=colors, edgecolor="white", zorder=3)
ax.bar_label(bars, fmt=lambda x: f"{x:.1f}件", padding=4, fontsize=10, fontweight="bold")

# 凡例
from matplotlib.patches import Patch
legend = [Patch(color="#e74c3c", label="人対車両"), Patch(color="#3498db", label="車両単独"), Patch(color="#2ecc71", label="車両相互")]
ax.legend(handles=legend, fontsize=10, loc="lower right")

ax.axvline(0, color="black", linewidth=0.8)
ax.set_xlabel("推計削減可能死亡数（件）", fontsize=11)
ax.set_title(
    f"非サポカー→サポカー化（レトロフィット）によるシナリオ別削減効果推計\n"
    f"合計推計削減: {total_reduction:.0f}件 ／ 目標ギャップ {gap}件 に対して {total_reduction/gap*100:.0f}%カバー",
    fontsize=13, fontweight="bold", pad=15
)
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "fig_retrofit_simulation.png"), dpi=300, bbox_inches="tight")
plt.close()
print("\nfig_retrofit_simulation.png 生成完了")
