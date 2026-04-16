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

MOTO_CODES = [31, 32, 33, 34, 35]

def load(year):
    df = pd.read_csv(f"accident_analysis/data/{year}/honhyo_{year}.csv", encoding="shift_jis")
    df["year"] = year
    return df

df20 = load(2020)
df24 = load(2024)

def moto_fatal(df):
    return df[
        df["当事者種別（当事者A）"].isin(MOTO_CODES) &
        (df["人身損傷程度（当事者A）"] == 1)
    ].copy()

fatal20 = moto_fatal(df20)
fatal24 = moto_fatal(df24)

# 昼夜: 11/12/13=昼間, 21/22/23=夜間
def add_labels(df):
    df["昼夜区分"] = df["昼夜"].apply(lambda x: "夜間" if x in [21, 22, 23] else "昼間")
    df["類型"] = df["事故類型"].apply(
        lambda x: "人対車両" if x == 1
        else ("車両相互" if 21 <= x <= 29 else
              ("車両単独" if 41 <= x <= 46 else "その他"))
    )
    return df

fatal20 = add_labels(fatal20)
fatal24 = add_labels(fatal24)

print("=== 自動二輪ライダー死亡事故 ===")
print(f"2020: {len(fatal20)}件  2024: {len(fatal24)}件  変化: {len(fatal24)-len(fatal20)}件 ({(len(fatal24)/len(fatal20)-1)*100:.1f}%)")

for df, yr in [(fatal20, 2020), (fatal24, 2024)]:
    print(f"\n{yr} 昼夜×類型:")
    print(pd.crosstab(df["昼夜区分"], df["類型"]))

# =================================================================
# 図1: 事故類型の構成比較（2020 vs 2024）
# =================================================================
fig, axes = plt.subplots(1, 2, figsize=(14, 6), facecolor="#f8f9fa")

for ax, df, yr in [(axes[0], fatal20, 2020), (axes[1], fatal24, 2024)]:
    ct = pd.crosstab(df["昼夜区分"], df["類型"])
    ct = ct.reindex(columns=["人対車両", "車両相互", "車両単独", "その他"], fill_value=0)
    ct = ct.reindex(["昼間", "夜間"], fill_value=0)

    colors = ["#e74c3c", "#3498db", "#2ecc71", "#bdc3c7"]
    ct.plot(kind="bar", ax=ax, color=colors, edgecolor="white", width=0.6)
    ax.set_title(f"{yr}年 自動二輪ライダー死亡（計{len(df)}件）\n昼夜×事故類型", fontsize=13, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylabel("死亡件数", fontsize=11)
    ax.legend(title="事故類型", fontsize=10)
    ax.tick_params(axis="x", rotation=0)
    for container in ax.containers:
        ax.bar_label(container, fontsize=9, padding=2)

plt.suptitle("自動二輪ライダー死亡事故の傾向（2020 vs 2024）", fontsize=14, fontweight="bold")
plt.tight_layout()
plt.savefig(os.path.join(OUT_DIR, "fig_motorcycle_fatal.png"), dpi=300, bbox_inches="tight")
plt.close()
print("\nfig_motorcycle_fatal.png 生成完了")
