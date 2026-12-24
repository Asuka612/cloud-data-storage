from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import require_admin
from app.models.user import User
from app.schemas.plan import (
    PlanCreateRequest,
    PlanDeleteResponse,
    PlanListResponse,
    PlanQuotaImpactResponse,
    PlanResponse,
    PlanStatusUpdateRequest,
    PlanUpdateRequest,
)
from app.services import plan_service

router = APIRouter(prefix="/plans", tags=["Admin - Plans"])


@router.get("", response_model=PlanListResponse)
def list_plans(
    is_active: bool | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db)
):
    return plan_service.list_plans(db, is_active=is_active, search=search)


@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan_detail(
    plan_id: str,
    db: Session = Depends(get_db)
):
    return plan_service.get_plan_detail(db, plan_id)


@router.get("/{plan_id}/quota-impact", response_model=PlanQuotaImpactResponse)
def check_plan_quota_impact(
    plan_id: str,
    new_storage_quota_bytes: int = Query(..., gt=0),
    db: Session = Depends(get_db)
):
    return plan_service.check_plan_quota_impact(
        db,
        plan_id=plan_id,
        new_storage_quota_bytes=new_storage_quota_bytes,
    )


@router.post("", response_model=PlanResponse, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return plan_service.create_plan(db, admin=admin, payload=payload)


@router.patch("/{plan_id}", response_model=PlanResponse)
def update_plan(
    plan_id: str,
    payload: PlanUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return plan_service.update_plan(db, admin=admin, plan_id=plan_id, payload=payload)


@router.patch("/{plan_id}/status", response_model=PlanResponse)
def update_plan_status(
    plan_id: str,
    payload: PlanStatusUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return plan_service.update_plan_status(
        db, admin=admin, plan_id=plan_id, is_active=payload.is_active
    )


@router.delete("/{plan_id}", response_model=PlanDeleteResponse)
def delete_plan(
    plan_id: str,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    return plan_service.delete_plan(db, admin=admin, plan_id=plan_id)
