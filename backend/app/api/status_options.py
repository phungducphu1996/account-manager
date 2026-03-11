from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models.status_option import StatusOption
from app.models.user import User
from app.schemas.status_option import (
    StatusOptionCreate,
    StatusOptionListResponse,
    StatusOptionOut,
    StatusOptionUpdate,
)

router = APIRouter(prefix='/status-options', tags=['status-options'])


@router.get('', response_model=StatusOptionListResponse)
def list_status_options(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> StatusOptionListResponse:
    query = select(StatusOption)
    count_query = select(func.count()).select_from(StatusOption)

    if active_only and current_user.role != 'admin':
        query = query.where(StatusOption.is_active.is_(True))
        count_query = count_query.where(StatusOption.is_active.is_(True))

    total = db.scalar(count_query) or 0
    items = db.scalars(
        query.order_by(StatusOption.id.asc()).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return StatusOptionListResponse(total=total, page=page, page_size=page_size, items=[StatusOptionOut.model_validate(i) for i in items])


@router.post('', response_model=StatusOptionOut, status_code=status.HTTP_201_CREATED)
def create_status_option(
    payload: StatusOptionCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> StatusOptionOut:
    existing = db.scalar(select(StatusOption).where(StatusOption.key == payload.key))
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Status key already exists')

    item = StatusOption(**payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return StatusOptionOut.model_validate(item)


@router.patch('/{status_id}', response_model=StatusOptionOut)
def update_status_option(
    status_id: int,
    payload: StatusOptionUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> StatusOptionOut:
    item = db.get(StatusOption, status_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Status option not found')

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(item, key, value)

    db.commit()
    db.refresh(item)
    return StatusOptionOut.model_validate(item)


@router.delete('/{status_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_status_option(status_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    item = db.get(StatusOption, status_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Status option not found')

    db.delete(item)
    db.commit()
