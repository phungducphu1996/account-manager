from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.db.session import get_db
from app.models.proxy import Proxy
from app.models.user import User
from app.schemas.proxy import ProxyCreate, ProxyListResponse, ProxyOut, ProxyUpdate

router = APIRouter(prefix='/proxies', tags=['proxies'])


@router.get('', response_model=ProxyListResponse)
def list_proxies(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> ProxyListResponse:
    total = db.scalar(select(func.count()).select_from(Proxy)) or 0
    proxies = db.scalars(
        select(Proxy)
        .order_by(Proxy.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ProxyListResponse(total=total, page=page, page_size=page_size, items=[ProxyOut.model_validate(p) for p in proxies])


@router.post('', response_model=ProxyOut, status_code=status.HTTP_201_CREATED)
def create_proxy(payload: ProxyCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> ProxyOut:
    proxy = Proxy(**payload.model_dump())
    db.add(proxy)
    db.commit()
    db.refresh(proxy)
    return ProxyOut.model_validate(proxy)


@router.get('/{proxy_id}', response_model=ProxyOut)
def get_proxy(proxy_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> ProxyOut:
    proxy = db.get(Proxy, proxy_id)
    if not proxy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Proxy not found')
    return ProxyOut.model_validate(proxy)


@router.patch('/{proxy_id}', response_model=ProxyOut)
def update_proxy(proxy_id: int, payload: ProxyUpdate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> ProxyOut:
    proxy = db.get(Proxy, proxy_id)
    if not proxy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Proxy not found')

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(proxy, key, value)

    db.commit()
    db.refresh(proxy)
    return ProxyOut.model_validate(proxy)


@router.delete('/{proxy_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_proxy(proxy_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    proxy = db.get(Proxy, proxy_id)
    if not proxy:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Proxy not found')
    db.delete(proxy)
    db.commit()
