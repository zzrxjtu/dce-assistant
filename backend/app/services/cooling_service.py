"""Cooling scheme comparison service for DCE-Assistant."""
import logging

from schemas.energy import CoolingInput, CoolingSchemeResult, CoolingCompareResult

logger = logging.getLogger(__name__)

# ── Cooling scheme reference data (based on industry benchmarks) ──────────────
COOLING_SCHEMES: dict[str, dict] = {
    "传统风冷": {
        "pue_contribution": 0.40,
        "capex_per_kw": 3_000,       # CNY per kW of IT load
        "opex_ratio": 0.08,           # fraction of capex per year
        "pros": [
            "技术成熟，运维简单",
            "初始投资相对较低",
            "供应商生态完善，零部件易得",
        ],
        "cons": [
            "PUE贡献大（0.3~0.5），整体能耗高",
            "机柜功率密度受限（≤10 kW/架）",
            "风机噪音较大，机房空间利用率低",
        ],
        "suitable_it_load_min": 0,
        "suitable_it_load_max": 5_000,
        "climate_sensitive": False,
    },
    "水冷系统": {
        "pue_contribution": 0.22,
        "capex_per_kw": 5_000,
        "opex_ratio": 0.07,
        "pros": [
            "制冷效率高，支持高密度机架（20~50 kW/架）",
            "适用于大规模数据中心商用部署",
            "可结合自然冷却节省能耗",
        ],
        "cons": [
            "用水量较大，水资源紧张地区需谨慎",
            "管路系统维护复杂，有漏液风险",
            "初始投资中等偏高",
        ],
        "suitable_it_load_min": 500,
        "suitable_it_load_max": 1_000_000,
        "climate_sensitive": False,
    },
    "液冷（浸没式）": {
        "pue_contribution": 0.06,
        "capex_per_kw": 12_000,
        "opex_ratio": 0.05,
        "pros": [
            "PUE贡献极低（<0.1），可实现PUE<1.1",
            "支持超高密度计算（>100 kW/架）",
            "显著降低碳排放，契合绿色数据中心要求",
        ],
        "cons": [
            "初始建设投资高",
            "需要专用浸没式服务器硬件",
            "维护技术门槛高，专业人才稀缺",
        ],
        "suitable_it_load_min": 200,
        "suitable_it_load_max": 1_000_000,
        "climate_sensitive": False,
    },
    "自然冷却（Free Cooling）": {
        "pue_contribution": 0.08,
        "capex_per_kw": 4_000,
        "opex_ratio": 0.04,
        "pros": [
            "年均运行能耗极低，节能效果突出",
            "环保且可减少碳排放",
            "北方寒冷气候可全年大比例使用",
        ],
        "cons": [
            "强烈依赖气候条件，南方高温地区效果差",
            "夏季需配合机械制冷，方案复杂度增加",
            "室外空气洁净度要求高",
        ],
        "suitable_it_load_min": 100,
        "suitable_it_load_max": 1_000_000,
        "climate_sensitive": True,
    },
}

# Free-cooling suitability index by region (0–1, higher = better)
CLIMATE_SUITABILITY: dict[str, float] = {
    "华北": 0.90,
    "东北": 1.00,
    "西北": 0.85,
    "华东": 0.50,
    "华中": 0.40,
    "华南": 0.20,
    "南方": 0.30,
    "西南": 0.60,
}

RECOMMENDATION_REASONS: dict[str, str] = {
    "传统风冷": "技术成熟、初投资低，适合预算有限的中小型数据中心",
    "水冷系统": "制冷效率与成本平衡最优，适合大规模高密度商业部署",
    "液冷（浸没式）": "PUE贡献最低，适合追求极致能效或超高密度AI计算场景",
    "自然冷却（Free Cooling）": "当地气候条件优良，可大幅降低运行能耗和碳排放",
}


class CoolingService:
    def compare(self, data: CoolingInput) -> CoolingCompareResult:
        climate_factor = CLIMATE_SUITABILITY.get(data.location, 0.5)
        results: list[CoolingSchemeResult] = []

        for name, spec in COOLING_SCHEMES.items():
            capex_total = spec["capex_per_kw"] * data.it_load_kw
            opex_annual = capex_total * spec["opex_ratio"]
            tco_5yr = capex_total + opex_annual * 5

            # Base suitability score (0–10)
            if spec["climate_sensitive"]:
                base_score = 5.0 + climate_factor * 5.0
            else:
                base_score = 7.0

            # Penalise if IT load is below the scheme's minimum
            if data.it_load_kw < spec["suitable_it_load_min"]:
                base_score -= 2.0

            # Extra penalty for immersion cooling on small deployments
            if name == "液冷（浸没式）" and data.it_load_kw < 500:
                base_score -= 1.5

            # Budget constraint penalty
            if (
                data.budget_million_cny is not None
                and capex_total / 1_000_000 > data.budget_million_cny * 1.5
            ):
                base_score -= 2.0

            suitability_score = round(max(0.0, min(10.0, base_score)), 1)

            results.append(
                CoolingSchemeResult(
                    scheme_name=name,
                    pue_contribution=spec["pue_contribution"],
                    capex_per_kw=spec["capex_per_kw"],
                    opex_annual_cny=round(opex_annual),
                    tco_5yr=round(tco_5yr),
                    suitability_score=suitability_score,
                    pros=spec["pros"],
                    cons=spec["cons"],
                    recommended=False,  # set after sorting
                )
            )

        # Sort by suitability score descending and mark the best
        results.sort(key=lambda x: x.suitability_score, reverse=True)
        best = results[0]
        results[0] = CoolingSchemeResult(
            **{**best.model_dump(), "recommended": True}
        )

        reason = RECOMMENDATION_REASONS.get(
            best.scheme_name,
            "综合评估得分最高的制冷方案",
        )
        # Customise Free Cooling reason with the actual location
        if best.scheme_name == "自然冷却（Free Cooling）":
            reason = f"{data.location}地区气候条件适宜，可大幅降低运行能耗和碳排放"

        return CoolingCompareResult(
            schemes=results,
            recommended_scheme=best.scheme_name,
            recommendation_reason=reason,
        )


cooling_service = CoolingService()
