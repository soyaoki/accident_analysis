import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import numpy as np
import os
import statsmodels.formula.api as smf

FONT_PATH = "/home/ubuntu/.local/share/fonts/NotoSansJP.ttf"
if os.path.exists(FONT_PATH):
    fm.fontManager.addfont(FONT_PATH)
    plt.rcParams["font.family"] = "Noto Sans JP"

OUT_DIR = "accident_analysis/output"

df24 = pd.read_csv("accident_analysis/data/2024/honhyo_2024.csv", encoding="shift_jis")

# 停滞シナリオ：夜間×人対車両×低速(≤40km/h)
stagnant = df24[
    (df24["昼夜"].isin([21, 22, 23])) &
    (df24["事故類型"] == 1) &
    (df24["速度規制（指定のみ）（当事者A）"].isin([1, 2, 3]))
].copy()

print(f"停滞シナリオ（夜間×人対車両×低速）: {len(stagnant)}件")

# サポカーフラグあり（対象外除く）
stagnant_sap = stagnant[stagnant["サポカー（当事者A）"].isin([1, 11])].copy()
print(f"うちサポカーフラグあり: {len(stagnant_sap)}件")
print(f"  サポカー(1): {len(stagnant_sap[stagnant_sap['サポカー（当事者A）']==1])}件")
print(f"  非サポカー(11): {len(stagnant_sap[stagnant_sap['サポカー（当事者A）']==11])}件")

# 死亡 = 人身損傷程度（当事者B）== 1
stagnant_sap["B死亡"] = (stagnant_sap["人身損傷程度（当事者B）"] == 1).astype(int)
stagnant_sap["is_sapoca"] = (stagnant_sap["サポカー（当事者A）"] == 1).astype(int)

# 致死率比較
for code, label in [(1, "サポカー"), (11, "非サポカー")]:
    sub = stagnant_sap[stagnant_sap["サポカー（当事者A）"] == code]
    dr = sub["B死亡"].mean() * 100
    n = len(sub)
    fatal = sub["B死亡"].sum()
    print(f"{label}: {n}件, 相手死亡={fatal}件, 致死率={dr:.2f}%")

# 参考：全体（停滞シナリオ非絞り）の致死率
all_sap = df24[df24["サポカー（当事者A）"].isin([1, 11])].copy()
all_sap["B死亡"] = (all_sap["人身損傷程度（当事者B）"] == 1).astype(int)
print("\n--- 参考：全体データの致死率 ---")
for code, label in [(1, "サポカー"), (11, "非サポカー")]:
    sub = all_sap[all_sap["サポカー（当事者A）"] == code]
    dr = sub["B死亡"].mean() * 100
    print(f"{label}: {len(sub)}件, 致死率={dr:.2f}%")

# ============================================================
# 図：停滞シナリオ vs 全体 のサポカー別致死率比較
# ============================================================
fig, axes = plt.subplots(1, 2, figsize=(13, 6), facecolor="#f8f9fa")

datasets = [
    ("全体（2024年）", all_sap, axes[0]),
    ("停滞シナリオ\n（夜間×人対車両×低速）", stagnant_sap, axes[1]),
]

colors = {"サポカー": "#3498db", "非サポカー": "#7f8c8d"}

for title, df, ax in datasets:
    rates = {}
    ns = {}
    for code, label in [(1, "サポカー"), (11, "非サポカー")]:
        sub = df[df["サポカー（当事者A）"] == code]
        rates[label] = sub["B死亡"].mean() * 100
        ns[label] = len(sub)

    bars = ax.bar(
        list(rates.keys()), list(rates.values()),
        color=[colors[k] for k in rates.keys()],
        width=0.5, edgecolor="white"
    )
    for bar, (label, rate) in zip(bars, rates.items()):
        ax.text(bar.get_x() + bar.get_width()/2, rate + 0.02,
                f"{rate:.2f}%\n(N={ns[label]:,})",
                ha="center", va="bottom", fontsize=11, fontweight="bold")

    ax.set_title(title, fontsize=13, fontweight="bold", pad=15)
    ax.set_ylabel("相手（当事者B）死亡率", fontsize=11)
    ax.set_ylim(0, max(rates.values()) * 1.4)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

plt.suptitle("サポカー別・相手死亡率：全体 vs 停滞シナリオ", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "fig_stagnant_sapoca.png"), dpi=300, bbox_inches="tight")
plt.close()
print("\nfig_stagnant_sapoca.png 生成完了")
