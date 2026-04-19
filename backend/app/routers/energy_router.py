"""
Energy tools router — PUE calculation, cooling scheme comparison, and
carbon emission estimation for DCE-Assistant.

Endpoints
---------
POST /energy/pue/calculate    — calculate PUE and get optimisation suggestions
GET  /energy/pue/history      — recent PUE records for the authenticated user
POST /energy/cooling/compare  — compare cooling schemes for a given IT load
POST /energy/carbon/estimate  — estimate annual carbon footprint
"""
import logging
from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from core.database import get_db
from routers.auth_router import get_current_user_required
from models.user import User
from services.pue_service import pue_service
from services.cooling_service import cooling_service
from services.carbon_service import carbon_service
from schemas.energy import (
    PUEInput, PUEResult,
    CoolingInput, CoolingCompareResult,
    CarbonInput, CarbonResult,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/energy", tags=["Energy Tools"])


# ── PUE ───────────────────────────────────────────────────────────────────────

@router.post(
    "/pue/calculate",
    response_model=PUEResult,
    summary="Calculate PUE and receive optimisation suggestions",
)
def calculate_pue(
    data: PUEInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """
    Compute the Power Usage Effectiveness (PUE) from individual power loads,
    rate the result against industry benchmarks, and persist the record.
    """
    result = pue_service.calculate(data)
    pue_service.save_record(db, str(current_user.id), data, result)
    return result


@router.get(
    "/pue/history",
    summary="Get recent PUE calculation history",
)
def pue_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """Return the 10 most recent PUE records for the authenticated user."""
    records = pue_service.get_history(db, str(current_user.id))
    return [
        {
            "id": r.id,
            "name": r.name,
            "pue": r.pue,
            "rating": r.rating,
            "it_load": r.it_load,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in records
    ]


# ── Cooling ───────────────────────────────────────────────────────────────────

@router.post(
    "/cooling/compare",
    response_model=CoolingCompareResult,
    summary="Compare cooling schemes for a given IT load and location",
)
def compare_cooling(
    data: CoolingInput,
    current_user: User = Depends(get_current_user_required),
):
    """
    Evaluate four mainstream cooling technologies (air cooling, water cooling,
    immersion liquid cooling, free cooling) against the supplied parameters and
    recommend the most suitable option.
    """
    return cooling_service.compare(data)


# ── Carbon ────────────────────────────────────────────────────────────────────

@router.post(
    "/carbon/estimate",
    response_model=CarbonResult,
    summary="Estimate annual carbon footprint of a data center",
)
def estimate_carbon(
    data: CarbonInput,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_required),
):
    """
    Estimate CO₂ emissions using regional grid emission factors, account for
    on-site PV generation, and calculate intuitive equivalents (trees, cars).
    The result is persisted to the database.
    """
    return carbon_service.estimate(data, db, str(current_user.id))
