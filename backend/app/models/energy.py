"""Energy efficiency domain models for DCE-Assistant."""
from sqlalchemy import Column, String, Float, JSON, DateTime, Integer
from sqlalchemy.sql import func
from core.database import Base


class PUERecord(Base):
    """Stores historical PUE calculation results per user."""
    __tablename__ = "pue_records"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)               # 数据中心名称
    it_load = Column(Float, nullable=False)             # IT设备负载 kW
    cooling_power = Column(Float, nullable=False)       # 制冷系统功耗 kW
    power_distribution = Column(Float, nullable=False)  # 供配电损耗 kW
    auxiliary = Column(Float, nullable=False)           # 照明等辅助 kW
    pue = Column(Float, nullable=False)                 # 计算得到的PUE值
    rating = Column(String)                             # 优秀/良好/一般/需优化
    suggestions = Column(JSON, default=list)            # 优化建议列表
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class CarbonReport(Base):
    """Stores carbon emission estimation reports per user."""
    __tablename__ = "carbon_reports"

    id = Column(String, primary_key=True)
    user_id = Column(String, nullable=False, index=True)
    name = Column(String)                               # 报告名称
    annual_kwh = Column(Float, nullable=False)          # 年用电量 kWh
    region = Column(String, nullable=False)             # 所在区域
    pv_capacity_kw = Column(Float, default=0)           # 光伏装机容量 kW
    total_carbon_tons = Column(Float)                   # 总碳排放 tCO2
    pv_reduction_tons = Column(Float, default=0)        # 光伏减碳量 tCO2
    net_carbon_tons = Column(Float)                     # 净碳排放 tCO2
    created_at = Column(DateTime(timezone=True), server_default=func.now())
