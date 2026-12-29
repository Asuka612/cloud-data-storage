from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.dependencies.auth import get_current_user
from app.models.user import User
from app.schemas.common import MessageResponse
from app.schemas.user_plan import SelectPlanResponse, UserPlansOverviewResponse
from app.services import user_plan_service

# Bộ định tuyến gói dịch vụ phía người dùng (đường dẫn gốc: /api/plans)
router = APIRouter(
    prefix="/api/plans",
    tags=["Plans"],
    dependencies=[Depends(get_current_user)],
)


# Lấy danh sách gói dịch vụ đang cung cấp kèm gói hiện tại và hóa đơn chờ thanh toán (nếu có)
@router.get("", response_model=UserPlansOverviewResponse)
def list_available_plans(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return user_plan_service.get_available_plans_for_user(db, current_user)


# Người dùng chọn gói dịch vụ: gói miễn phí kích hoạt ngay, gói trả phí tạo đơn chờ thanh toán
@router.post("/{plan_id}/select", response_model=SelectPlanResponse)
def select_plan(
    plan_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return user_plan_service.select_plan_for_user(db, user=current_user, plan_id=plan_id)


# Hủy yêu cầu chọn gói đang chờ thanh toán
@router.delete("/pending", response_model=MessageResponse)
def cancel_pending_order(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_plan_service.cancel_pending_plan_order(db, user=current_user)
    return {"message": "Đã hủy yêu cầu nâng cấp gói đang chờ thanh toán."}
