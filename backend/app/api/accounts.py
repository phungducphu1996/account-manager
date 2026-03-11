from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import asc, desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user, require_admin
from app.db.session import get_db
from app.models.account import EtsyAccount
from app.models.proxy import Proxy
from app.models.status_option import StatusOption
from app.models.user import User
from app.schemas.account import (
    AccountCreate,
    AccountImportRequest,
    AccountImportResponse,
    AccountListResponse,
    AccountOut,
    AccountPatch,
    AssignProxyRequest,
    AssignUserRequest,
    BulkAssignRequest,
    BulkAssignProxyRequest,
    BulkStatusRequest,
)
from app.services.account_import import import_accounts_from_payload
from app.services.serializers import account_to_schema

router = APIRouter(prefix='/accounts', tags=['accounts'])


def apply_account_filters(
    query,
    *,
    current_user: User,
    user_id: UUID | None,
    status_id: int | None,
    account_type: str | None,
    hide_dead: bool,
    search: str | None,
    dead_status_id: int | None,
):
    if current_user.role != 'admin':
        query = query.where(EtsyAccount.assigned_user_id == current_user.id)
    elif user_id:
        query = query.where(EtsyAccount.assigned_user_id == user_id)

    if status_id:
        query = query.where(EtsyAccount.status_id == status_id)

    if account_type:
        query = query.where(EtsyAccount.account_type == account_type)

    if hide_dead and dead_status_id is not None:
        query = query.where(EtsyAccount.status_id != dead_status_id)

    if search:
        query = query.where(EtsyAccount.mail.ilike(f'%{search}%'))

    return query


def resolve_auto_proxy(db: Session) -> int | None:
    load_count = func.count(EtsyAccount.id)
    next_proxy = db.execute(
        select(Proxy.id, load_count.label('load'))
        .outerjoin(EtsyAccount, EtsyAccount.proxy_id == Proxy.id)
        .where(Proxy.is_active.is_(True))
        .group_by(Proxy.id)
        .order_by(load_count.asc(), Proxy.id.asc())
        .limit(1)
    ).first()
    if not next_proxy:
        return None
    return int(next_proxy[0])


@router.get('', response_model=AccountListResponse)
def list_accounts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    user_id: UUID | None = Query(default=None),
    status_id: int | None = Query(default=None),
    account_type: str | None = Query(default=None),
    hide_dead: bool = Query(default=True),
    search: str | None = Query(default=None),
    sort_by: str = Query(default='updated_at'),
    sort_order: str = Query(default='desc', pattern='^(asc|desc)$'),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AccountListResponse:
    dead_status_id = db.scalar(select(StatusOption.id).where(StatusOption.key == 'dead'))

    count_query = apply_account_filters(
        select(func.count()).select_from(EtsyAccount),
        current_user=current_user,
        user_id=user_id,
        status_id=status_id,
        account_type=account_type,
        hide_dead=hide_dead,
        search=search,
        dead_status_id=dead_status_id,
    )
    total = db.scalar(count_query) or 0

    sort_map = {
        'updated_at': EtsyAccount.updated_at,
        'created_at': EtsyAccount.created_at,
        'mail': EtsyAccount.mail,
    }
    sort_column = sort_map.get(sort_by, EtsyAccount.updated_at)
    ordering = desc(sort_column) if sort_order == 'desc' else asc(sort_column)

    query = apply_account_filters(
        select(EtsyAccount).options(
            joinedload(EtsyAccount.status),
            joinedload(EtsyAccount.assigned_user),
            joinedload(EtsyAccount.proxy),
        ),
        current_user=current_user,
        user_id=user_id,
        status_id=status_id,
        account_type=account_type,
        hide_dead=hide_dead,
        search=search,
        dead_status_id=dead_status_id,
    )

    accounts = db.scalars(query.order_by(ordering).offset((page - 1) * page_size).limit(page_size)).all()
    items = [account_to_schema(account) for account in accounts]
    return AccountListResponse(total=total, page=page, page_size=page_size, items=items)


@router.get('/{account_id}', response_model=AccountOut)
def get_account(account_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)) -> AccountOut:
    account = db.scalar(
        select(EtsyAccount)
        .where(EtsyAccount.id == account_id)
        .options(joinedload(EtsyAccount.status), joinedload(EtsyAccount.assigned_user), joinedload(EtsyAccount.proxy))
    )
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Account not found')

    if current_user.role != 'admin' and account.assigned_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Forbidden')

    return account_to_schema(account)


@router.post('', response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> AccountOut:
    data = payload.model_dump(exclude_none=True, by_alias=False)
    password = data.pop('password')
    auto_assign_proxy = data.pop('auto_assign_proxy', False)

    if auto_assign_proxy and not data.get('proxy_id'):
        data['proxy_id'] = resolve_auto_proxy(db)

    account = EtsyAccount(passwd=password, **data)
    db.add(account)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Account mail already exists') from exc

    db.refresh(account)
    hydrated = db.scalar(
        select(EtsyAccount)
        .where(EtsyAccount.id == account.id)
        .options(joinedload(EtsyAccount.status), joinedload(EtsyAccount.assigned_user), joinedload(EtsyAccount.proxy))
    )
    return account_to_schema(hydrated)


@router.post('/import-csv', response_model=AccountImportResponse)
def import_accounts_csv(
    payload: AccountImportRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AccountImportResponse:
    return import_accounts_from_payload(db, payload)


@router.patch('/{account_id}', response_model=AccountOut)
def patch_account(
    account_id: int,
    payload: AccountPatch,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AccountOut:
    account = db.scalar(
        select(EtsyAccount)
        .where(EtsyAccount.id == account_id)
        .options(joinedload(EtsyAccount.status), joinedload(EtsyAccount.assigned_user), joinedload(EtsyAccount.proxy))
    )
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Account not found')

    if current_user.role != 'admin' and account.assigned_user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Forbidden')

    data = payload.model_dump(exclude_unset=True, exclude_none=False, by_alias=False)
    if current_user.role != 'admin':
        allowed_fields = {'status_id', 'note', 'two_fa', 'city_login'}
        disallowed = [field for field in data if field not in allowed_fields]
        if disallowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f'Users can only update: {", ".join(sorted(allowed_fields))}',
            )

    for key, value in data.items():
        if key == 'password':
            setattr(account, 'passwd', value)
        else:
            setattr(account, key, value)

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail='Unable to update account') from exc

    db.refresh(account)
    return account_to_schema(account)


@router.delete('/{account_id}', status_code=status.HTTP_204_NO_CONTENT)
def delete_account(account_id: int, db: Session = Depends(get_db), _: User = Depends(require_admin)) -> None:
    account = db.get(EtsyAccount, account_id)
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Account not found')
    db.delete(account)
    db.commit()


@router.post('/bulk-status')
def bulk_status_update(
    payload: BulkStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> dict:
    query = select(EtsyAccount).where(EtsyAccount.id.in_(payload.account_ids))
    if current_user.role != 'admin':
        query = query.where(EtsyAccount.assigned_user_id == current_user.id)

    accounts = db.scalars(query).all()
    if not accounts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No accounts found')

    if len(accounts) != len(payload.account_ids) and current_user.role != 'admin':
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail='Some accounts are not assigned to you')

    for account in accounts:
        account.status_id = payload.status_id

    db.commit()
    return {'updated': len(accounts)}


@router.post('/bulk-assign')
def bulk_assign_user(
    payload: BulkAssignRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict:
    accounts = db.scalars(select(EtsyAccount).where(EtsyAccount.id.in_(payload.account_ids))).all()
    if not accounts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No accounts found')

    for account in accounts:
        account.assigned_user_id = payload.user_id

    db.commit()
    return {'updated': len(accounts)}


@router.post('/bulk-assign-proxy')
def bulk_assign_proxy(
    payload: BulkAssignProxyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> dict:
    accounts = db.scalars(select(EtsyAccount).where(EtsyAccount.id.in_(payload.account_ids))).all()
    if not accounts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='No accounts found')

    for account in accounts:
        account.proxy_id = payload.proxy_id

    db.commit()
    return {'updated': len(accounts)}


@router.post('/{account_id}/assign-user', response_model=AccountOut)
def assign_user(
    account_id: int,
    payload: AssignUserRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AccountOut:
    account = db.scalar(
        select(EtsyAccount)
        .where(EtsyAccount.id == account_id)
        .options(joinedload(EtsyAccount.status), joinedload(EtsyAccount.assigned_user), joinedload(EtsyAccount.proxy))
    )
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Account not found')

    account.assigned_user_id = payload.user_id
    db.commit()
    db.refresh(account)
    return account_to_schema(account)


@router.post('/{account_id}/assign-proxy', response_model=AccountOut)
def assign_proxy(
    account_id: int,
    payload: AssignProxyRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> AccountOut:
    account = db.scalar(
        select(EtsyAccount)
        .where(EtsyAccount.id == account_id)
        .options(joinedload(EtsyAccount.status), joinedload(EtsyAccount.assigned_user), joinedload(EtsyAccount.proxy))
    )
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail='Account not found')

    account.proxy_id = payload.proxy_id
    db.commit()
    db.refresh(account)
    return account_to_schema(account)
