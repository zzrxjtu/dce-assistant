"""PUE calculation engine for DCE-Assistant."""
import uuid
import logging

from sqlalchemy.orm import Session

from schemas.energy import PUEInput, PUEResult
from models.energy import PUERecord

logger = logging.getLogger(__name__)

# ── Industry benchmarks ───────────────────────────────────────────────────────
BENCHMARKS = {
    "world_average": 1.58,
    "china_average": 1.49,
    "top_cloud": 1.12,
    "green_dc_standard": 1.3,
    "excellent_threshold": 1.2,
    "good_threshold": 1.5,
    "acceptable_threshold": 2.0,
}


class PUEService:
    # ── Calculation ───────────────────────────────────────────────────────────

    def calculate(self, data: PUEInput) -> PUEResult:
        total = (
            data.it_load
            + data.cooling_power
            + data.power_distribution
            + data.auxiliary
        )
        pue = total / data.it_load
        dcie = (1 / pue) * 100

        # Rating tier
        if pue < 1.2:
            rating, color = "优秀", "green"
        elif pue < 1.5:
            rating, color = "良好", "blue"
        elif pue < 2.0:
            rating, color = "一般", "orange"
        else:
            rating, color = "需优化", "red"

        # Percentage breakdown by category
        breakdown = {
            "IT设备": round(data.it_load / total * 100, 1),
            "制冷系统": round(data.cooling_power / total * 100, 1),
            "供配电": round(data.power_distribution / total * 100, 1),
            "辅助设施": round(data.auxiliary / total * 100, 1),
        }

        # Actionable suggestions
        suggestions: list[str] = []
        cooling_ratio = data.cooling_power / data.it_load

        if cooling_ratio > 0.4:
            suggestions.append(
                f"制冷功耗占IT负载的{cooling_ratio:.0%}，建议引入液冷或自然冷却（Free Cooling）方案"
            )
        if data.power_distribution / data.it_load > 0.1:
            suggestions.append(
                "供配电损耗偏高（占IT负载>10%），建议升级为高效UPS（效率>95%）"
            )
        if pue > 1.5:
            suggestions.append(
                "整体PUE超过1.5，建议部署DCIM（数据中心基础设施管理）系统，实现精细化能耗调控"
            )
        if data.it_load < 500:
            suggestions.append(
                "IT规模较小（<500 kW），可考虑模块化数据中心架构，降低基础设施能耗占比"
            )
        if not suggestions:
            suggestions.append(
                "能效表现良好！建议持续监控并探索AI驱动的动态冷量调节，进一步逼近行业领先水平"
            )

        return PUEResult(
            pue=round(pue, 4),
            dcie_percent=round(dcie, 2),
            total_power=round(total, 2),
            rating=rating,
            rating_color=color,
            breakdown=breakdown,
            suggestions=suggestions,
            benchmark={
                "world_average": BENCHMARKS["world_average"],
                "china_average": BENCHMARKS["china_average"],
                "top_cloud": BENCHMARKS["top_cloud"],
                "your_pue": round(pue, 4),
            },
        )

    # ── Persistence ───────────────────────────────────────────────────────────

    def save_record(
        self,
        db: Session,
        user_id: str,
        data: PUEInput,
        result: PUEResult,
    ) -> PUERecord:
        record = PUERecord(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=data.name,
            it_load=data.it_load,
            cooling_power=data.cooling_power,
            power_distribution=data.power_distribution,
            auxiliary=data.auxiliary,
            pue=result.pue,
            rating=result.rating,
            suggestions=result.suggestions,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
        return record

    def get_history(self, db: Session, user_id: str) -> list[PUERecord]:
        return (
            db.query(PUERecord)
            .filter(PUERecord.user_id == user_id)
            .order_by(PUERecord.created_at.desc())
            .limit(10)
            .all()
        )


pue_service = PUEService()
