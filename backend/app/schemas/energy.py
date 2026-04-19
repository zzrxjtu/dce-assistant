"""Pydantic schemas for energy efficiency domain tools."""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ── PUE ───────────────────────────────────────────────────────────────────────

class PUEInput(BaseModel):
    name: str = "我的数据中心"
    it_load: float = Field(..., gt=0, description="IT设备负载 (kW)")
    cooling_power: float = Field(..., ge=0, description="制冷系统功耗 (kW)")
    power_distribution: float = Field(..., ge=0, description="供配电损耗 (kW)")
    auxiliary: float = Field(..., ge=0, description="照明等辅助设施 (kW)")


class PUEResult(BaseModel):
    pue: float
    dcie_percent: float
    total_power: float
    rating: str
    rating_color: str
    breakdown: dict
    suggestions: List[str]
    benchmark: dict


# ── Cooling ───────────────────────────────────────────────────────────────────

class CoolingInput(BaseModel):
    it_load_kw: float = Field(..., gt=0, description="IT设备负载 (kW)")
    location: str = Field("华南", description="数据中心所在区域")
    budget_million_cny: Optional[float] = Field(
        None, ge=0, description="建设预算 (百万元，可选)"
    )


class CoolingSchemeResult(BaseModel):
    scheme_name: str
    pue_contribution: float
    capex_per_kw: float
    opex_annual_cny: float
    tco_5yr: float
    suitability_score: float
    pros: List[str]
    cons: List[str]
    recommended: bool


class CoolingCompareResult(BaseModel):
    schemes: List[CoolingSchemeResult]
    recommended_scheme: str
    recommendation_reason: str


# ── Carbon ────────────────────────────────────────────────────────────────────

class CarbonInput(BaseModel):
    name: str = "碳排放估算"
    annual_kwh: float = Field(..., gt=0, description="年用电量 (kWh)")
    region: str = Field(
        ...,
        description="所在区域: 华北/华东/华南/华中/西北/东北/西南",
    )
    pv_capacity_kw: float = Field(0, ge=0, description="光伏装机容量 (kW，可选)")


class CarbonResult(BaseModel):
    annual_kwh: float
    region: str
    emission_factor: float          # tCO2/MWh
    gross_carbon_tons: float        # 总排放 tCO2
    pv_annual_kwh: float            # 光伏年发电量 kWh
    pv_reduction_tons: float        # 光伏减碳 tCO2
    net_carbon_tons: float          # 净排放 tCO2
    carbon_intensity: float         # tCO2/MWh (实际强度)
    equivalent_trees: int           # 等效需种树数
    equivalent_cars: float          # 等效燃油车辆数/年
    reduction_potential: dict       # 各措施减碳潜力
