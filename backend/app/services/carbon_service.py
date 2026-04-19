"""Carbon emission estimation service for DCE-Assistant data centers."""
import uuid
import logging
from sqlalchemy.orm import Session

from schemas.energy import CarbonInput, CarbonResult
from models.energy import CarbonReport

logger = logging.getLogger(__name__)

# ── China regional grid emission factors (tCO2/MWh) — 2023 SEEA data ─────────
EMISSION_FACTORS: dict[str, float] = {
    "华北": 0.8843,
    "东北": 0.7576,
    "华东": 0.7035,
    "华中": 0.5257,
    "西北": 0.6671,
    "南方":  0.4467,
    "华南": 0.4467,
    "西南": 0.3350,
}

# Average annual PV yield (kWh/kWp) by region
PV_OUTPUT_FACTOR: dict[str, float] = {
    "华北": 1_350,
    "东北": 1_200,
    "华东": 1_100,
    "华中": 1_000,
    "西北": 1_500,
    "华南": 1_200,
    "南方":  1_200,
    "西南": 1_150,
}


class CarbonService:
    def estimate(
        self,
        data: CarbonInput,
        db: Session | None = None,
        user_id: str | None = None,
    ) -> CarbonResult:
        factor = EMISSION_FACTORS.get(data.region, 0.60)        # tCO2/MWh
        pv_factor = PV_OUTPUT_FACTOR.get(data.region, 1_200)   # kWh/kWp·yr

        # ── Gross carbon footprint ────────────────────────────────────────────
        gross_carbon = (data.annual_kwh / 1_000) * factor       # tCO2

        # ── PV offset ─────────────────────────────────────────────────────────
        pv_annual_kwh = (
            data.pv_capacity_kw * pv_factor if data.pv_capacity_kw > 0 else 0.0
        )
        pv_reduction = (pv_annual_kwh / 1_000) * factor          # tCO2

        net_carbon = max(0.0, gross_carbon - pv_reduction)
        carbon_intensity = (
            gross_carbon / (data.annual_kwh / 1_000)
            if data.annual_kwh > 0
            else 0.0
        )

        # ── Intuitive equivalents ─────────────────────────────────────────────
        equivalent_trees = int(net_carbon * 50)        # ~50 trees absorb 1 tCO2/yr
        equivalent_cars = round(net_carbon / 2.3, 1)   # average car ~2.3 tCO2/yr

        # ── Reduction potential per measure ──────────────────────────────────
        reduction_potential = {
            "提升PUE至1.3（绿色数据中心标准）": round(gross_carbon * 0.15, 2),
            "100%购买绿色电力（绿电/RECS）": round(gross_carbon * 0.95, 2),
            f"光伏扩容至{int(data.pv_capacity_kw * 2)} kW": round(pv_reduction, 2),
            "实施液冷改造（PUE<1.1）": round(gross_carbon * 0.25, 2),
        }

        result = CarbonResult(
            annual_kwh=data.annual_kwh,
            region=data.region,
            emission_factor=factor,
            gross_carbon_tons=round(gross_carbon, 2),
            pv_annual_kwh=round(pv_annual_kwh, 0),
            pv_reduction_tons=round(pv_reduction, 2),
            net_carbon_tons=round(net_carbon, 2),
            carbon_intensity=round(carbon_intensity, 4),
            equivalent_trees=equivalent_trees,
            equivalent_cars=equivalent_cars,
            reduction_potential=reduction_potential,
        )

        # ── Persist to DB (optional) ──────────────────────────────────────────
        if db is not None and user_id is not None:
            try:
                report = CarbonReport(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    name=data.name,
                    annual_kwh=data.annual_kwh,
                    region=data.region,
                    pv_capacity_kw=data.pv_capacity_kw,
                    total_carbon_tons=gross_carbon,
                    pv_reduction_tons=pv_reduction,
                    net_carbon_tons=net_carbon,
                )
                db.add(report)
                db.commit()
            except Exception as e:
                logger.warning("Failed to persist CarbonReport: %s", e)
                db.rollback()

        return result


carbon_service = CarbonService()
