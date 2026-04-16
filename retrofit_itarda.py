import pandas as pd

df24 = pd.read_csv("accident_analysis/data/2024/honhyo_2024.csv", encoding="shift_jis")

# 非サポカー（11）に絞る
non_sap = df24[df24["サポカー（当事者A）"] == 11].copy()
non_sap["B死亡"] = (non_sap["人身損傷程度（当事者B）"] == 1).astype(int)
non_sap["A死亡"] = (non_sap["人身損傷程度（当事者A）"] == 1).astype(int)
non_sap["昼夜区分"] = non_sap["昼夜"].apply(lambda x: "夜間" if x in [21, 22, 23] else "昼間")

# 事故類型コード（詳細）
TYPE_MAP = {
    1:  "人対車両",
    21: "出会い頭",
    22: "追突",
    23: "右折時",
    24: "左折時",
    25: "正面衝突",
    41: "車両単独",
    42: "車両単独",
    43: "車両単独",
    44: "車両単独",
    45: "車両単独",
    46: "車両単独",
}
non_sap["類型詳細"] = non_sap["事故類型"].map(TYPE_MAP).fillna("その他")

# -------------------------------------------------------
# A死亡・B死亡の内訳確認
# -------------------------------------------------------
print("=== 非サポカー A死亡・B死亡 事故類型×昼夜 内訳 ===")
summary = non_sap.groupby(["類型詳細", "昼夜区分"])[["A死亡","B死亡"]].sum()
summary["合計死亡"] = summary["A死亡"] + summary["B死亡"]
summary = summary.sort_values("合計死亡", ascending=False)
print(summary)
print(f"\nA死亡合計: {non_sap['A死亡'].sum()}  B死亡合計: {non_sap['B死亡'].sum()}  総計: {non_sap['A死亡'].sum()+non_sap['B死亡'].sum()}")

# -------------------------------------------------------
# ADAS効果率の設定
# -------------------------------------------------------
# AEB (ITARDA No.133 実測値・第2世代軽乗用車)
# LKA/DMS/誤発進抑制は日本での定量データなし → 欧州SWOV・EURO NCAP参考値 + 保守的仮定
#   LKA(車線逸脱): EURO NCAP参考 ~25%、保守的に20%
#   DMS(居眠り・漫然): SWOV参考 ~25%、保守的に20%
#   誤発進抑制: 保守的に20%（ペダル踏み間違い限定）
# ※ AEB以外は"仮定値"として明示する

ADAS = {
    # (類型, 昼夜, 対象): (効果率, 主要技術, データソース)
    ("人対車両", "昼間", "B"): (0.176, "AEB",    "ITARDA No.133実測"),
    ("人対車両", "夜間", "B"): (0.218, "AEB",    "ITARDA No.133実測"),
    ("追突",     "昼間", "B"): (0.629, "AEB",    "ITARDA No.133実測"),
    ("追突",     "夜間", "B"): (0.629, "AEB",    "ITARDA No.133実測"),
    ("出会い頭", "昼間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("出会い頭", "夜間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("右折時",   "昼間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("右折時",   "夜間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("正面衝突", "昼間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("正面衝突", "夜間", "B"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("車両単独", "昼間", "B"): (0.0,   "—",      "B死亡なし"),
    ("車両単独", "夜間", "B"): (0.0,   "—",      "B死亡なし"),
    # A死亡への効果（ドライバー自身）
    ("人対車両", "昼間", "A"): (0.176, "AEB",    "ITARDA No.133実測"),
    ("人対車両", "夜間", "A"): (0.218, "AEB",    "ITARDA No.133実測"),
    ("追突",     "昼間", "A"): (0.629, "AEB",    "ITARDA No.133実測"),
    ("追突",     "夜間", "A"): (0.629, "AEB",    "ITARDA No.133実測"),
    ("出会い頭", "昼間", "A"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("出会い頭", "夜間", "A"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("右折時",   "昼間", "A"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("右折時",   "夜間", "A"): (0.065, "AEB",    "ITARDA No.133推計"),
    ("正面衝突", "昼間", "A"): (0.200, "LKA+DMS","仮定値・欧州参考"),
    ("正面衝突", "夜間", "A"): (0.200, "LKA+DMS","仮定値・欧州参考"),
    ("車両単独", "昼間", "A"): (0.200, "LKA+DMS","仮定値・欧州参考"),
    ("車両単独", "夜間", "A"): (0.200, "LKA+DMS","仮定値・欧州参考"),
}

# -------------------------------------------------------
# 類型×昼夜 ごとに A死亡・B死亡それぞれ集計
# -------------------------------------------------------
rows = []
for (t, dn), grp in non_sap.groupby(["類型詳細", "昼夜区分"]):
    for ab in ["A", "B"]:
        deaths = grp[f"{ab}死亡"].sum()
        if deaths == 0:
            continue
        rate, tech, src = ADAS.get((t, dn, ab), (0.065, "AEB推計", "保守"))
        reduction = deaths * rate
        rows.append({
            "類型": t, "昼夜": dn, "対象": ab,
            "死亡数": deaths,
            "効果率": f"{rate*100:.1f}%",
            "主要技術": tech,
            "データ": src,
            "削減推計": round(reduction, 1),
        })

result = pd.DataFrame(rows).sort_values("削減推計", ascending=False)
print("\n=== ADAS別・シナリオ別 削減推計（AEB+LKA/DMS仮定） ===")
print(result.to_string(index=False))

total_deaths = non_sap["A死亡"].sum() + non_sap["B死亡"].sum()
total_red_aeb   = result[result["主要技術"]=="AEB"]["削減推計"].sum()
total_red_other = result[result["主要技術"].str.contains("LKA")]["削減推計"].sum()
total_red = result["削減推計"].sum()
print(f"\n非サポカー総死亡: {total_deaths}件")
print(f"  AEB効果分:     {total_red_aeb:.0f}件")
print(f"  LKA/DMS効果分: {total_red_other:.0f}件（仮定値）")
print(f"  合計削減推計:  {total_red:.0f}件  ({total_red/total_deaths*100:.1f}%)")

# ----
# 半減シナリオ再考
# ----
CURRENT = 2598
TARGET  = 2784 // 2   # 1392
GAP     = CURRENT - TARGET  # 1206

print(f"\n=== 半減シナリオ試算（ITARDA実測+LKA/DMS仮定版） ===")

coverage = 0.50
# ①レトロフィット: AEB+LKA/DMS全体を50%普及
retrofit_red = total_red * coverage
print(f"① レトロフィット（50%普及 × AEB実測+LKA/DMS仮定）: -{retrofit_red:.0f}名")
print(f"   内訳 AEB: -{total_red_aeb*coverage:.0f}名  LKA/DMS: -{total_red_other*coverage:.0f}名（仮定値）")
after_1 = CURRENT - retrofit_red

# ②高度AEB義務化: 夜間×人対車両×低速 254名 × 21.8%
target_2 = 254
rate_2 = 0.218
red_2 = target_2 * rate_2
print(f"② 高度AEB義務化（夜間人対車両254名 × 21.8%）: -{red_2:.0f}名")
after_2 = after_1 - red_2

# ③インフラ・救急: 残差から逆算（目標1392、④自然更新310名）
natural = 310
infra_needed = after_2 - natural - TARGET
print(f"③ インフラ・救急（目標達成に必要な削減・逆算）: -{infra_needed:.0f}名")
after_3 = after_2 - infra_needed

# ④自然更新
print(f"④ 自然更新（-46.5名/年×6.6年）: -{natural}名")
after_4 = after_3 - natural

print(f"\n最終予測: {after_4:.0f}名（目標: {TARGET}名）")
print(f"\n--- ギャップ分析 ---")
gap = CURRENT - TARGET
adas_total = retrofit_red + red_2
print(f"必要削減数: {gap}名")
print(f"ADAS合計寄与（①+②）: {adas_total:.0f}名  ({adas_total/gap*100:.1f}%)")
print(f"自然更新（④）:        {natural}名  ({natural/gap*100:.1f}%)")
print(f"インフラ・救急（③）:  {infra_needed:.0f}名  ({infra_needed/gap*100:.1f}%)")
