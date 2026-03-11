import re
import unicodedata
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.account import EtsyAccount
from app.models.proxy import Proxy
from app.models.status_option import StatusOption
from app.models.user import User
from app.schemas.account import AccountImportRequest, AccountImportResponse, AccountImportResult

USER_ALIAS_TO_USERNAME = {
    'khi': 'teamkhi',
    'duc': 'teamduc',
    'thao': 'teamthao',
    'luna': 'luna',
}

STATUS_COLOR_PALETTE = [
    '#22c55e',
    '#3b82f6',
    '#f59e0b',
    '#ef4444',
    '#14b8a6',
    '#8b5cf6',
    '#06b6d4',
    '#f97316',
]


def normalize_text(value: str | None) -> str:
    if not value:
        return ''
    # Handle Vietnamese D with stroke before ASCII folding.
    safe_value = value.replace('Đ', 'D').replace('đ', 'd')
    normalized = unicodedata.normalize('NFKD', safe_value)
    normalized = normalized.encode('ascii', 'ignore').decode('ascii')
    normalized = re.sub(r'\s+', ' ', normalized).strip().lower()
    return normalized


def slugify_status_key(value: str) -> str:
    slug = normalize_text(value)
    slug = re.sub(r'[^a-z0-9]+', '-', slug).strip('-')
    return slug or 'status'


def pick_status_color(slug_key: str) -> str:
    seed = sum(ord(char) for char in slug_key)
    return STATUS_COLOR_PALETTE[seed % len(STATUS_COLOR_PALETTE)]


def get_cell(row: dict[str, Any], header: str | None) -> str:
    if not header:
        return ''
    raw = row.get(header)
    if raw is None:
        return ''
    return str(raw).strip()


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


def build_status_lookup(db: Session) -> tuple[dict[str, StatusOption], dict[str, StatusOption]]:
    statuses = db.scalars(select(StatusOption)).all()
    by_key = {normalize_text(status.key): status for status in statuses}
    by_label = {normalize_text(status.label): status for status in statuses}
    return by_key, by_label


def build_user_lookup(db: Session) -> dict[str, User]:
    usernames = sorted(set(USER_ALIAS_TO_USERNAME.values()))
    users = db.scalars(select(User).where(User.username.in_(usernames), User.is_active.is_(True))).all()
    return {user.username: user for user in users}


def resolve_assigned_user(raw_user: str, users_by_username: dict[str, User]) -> tuple[Any, str | None, str]:
    if not raw_user:
        return None, None, 'created'

    alias = normalize_text(raw_user)
    mapped_username = USER_ALIAS_TO_USERNAME.get(alias)
    if not mapped_username:
        return None, None, 'unknown_user_unassigned'

    user = users_by_username.get(mapped_username)
    if not user:
        return None, None, 'unknown_user_unassigned'

    return user.id, user.username, 'created'


def resolve_or_create_status(
    db: Session,
    raw_status: str,
    fallback_status_id: int | None,
    by_key: dict[str, StatusOption],
    by_label: dict[str, StatusOption],
) -> tuple[StatusOption | None, str | None]:
    normalized = normalize_text(raw_status)
    if not normalized:
        if fallback_status_id is None:
            return None, 'invalid_status'
        fallback = db.get(StatusOption, fallback_status_id)
        if not fallback:
            return None, 'invalid_status'
        by_key[normalize_text(fallback.key)] = fallback
        by_label[normalize_text(fallback.label)] = fallback
        return fallback, None

    existing = by_key.get(normalized) or by_label.get(normalized)
    if existing:
        return existing, None

    label = raw_status.strip()[:100] or raw_status[:100]
    base_key = slugify_status_key(raw_status)
    candidate = base_key
    suffix = 2
    while normalize_text(candidate) in by_key:
        candidate = f'{base_key}-{suffix}'
        suffix += 1

    status = StatusOption(
        key=candidate,
        label=label,
        color=pick_status_color(candidate),
        is_active=True,
    )
    db.add(status)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        refreshed_by_key, refreshed_by_label = build_status_lookup(db)
        by_key.update(refreshed_by_key)
        by_label.update(refreshed_by_label)
        return by_key.get(normalized) or by_label.get(normalized), None

    by_key[normalize_text(status.key)] = status
    by_label[normalize_text(status.label)] = status
    return status, None


def import_accounts_from_payload(db: Session, payload: AccountImportRequest) -> AccountImportResponse:
    created_count = 0
    skipped_count = 0
    error_count = 0
    results: list[AccountImportResult] = []

    status_by_key, status_by_label = build_status_lookup(db)
    users_by_username = build_user_lookup(db)

    mapping = payload.mapping
    defaults = payload.defaults

    for row_index, row in enumerate(payload.rows, start=1):
        mail = get_cell(row, mapping.mail).lower()
        password = get_cell(row, mapping.password)

        if not mail:
            results.append(AccountImportResult(row_index=row_index, mail=None, action='error', reason='missing_mail'))
            error_count += 1
            continue

        if not password:
            results.append(AccountImportResult(row_index=row_index, mail=mail, action='error', reason='missing_pass'))
            error_count += 1
            continue

        existing = db.scalar(select(EtsyAccount.id).where(func.lower(EtsyAccount.mail) == mail))
        if existing:
            results.append(AccountImportResult(row_index=row_index, mail=mail, action='skipped', reason='mail_exists'))
            skipped_count += 1
            continue

        status_raw = get_cell(row, mapping.status)
        status, status_error = resolve_or_create_status(
            db,
            status_raw,
            defaults.fallback_status_id,
            status_by_key,
            status_by_label,
        )
        if status_error or not status:
            results.append(AccountImportResult(row_index=row_index, mail=mail, action='error', reason='invalid_status'))
            error_count += 1
            continue

        assigned_user_raw = get_cell(row, mapping.assigned_user)
        assigned_user_id, assigned_username, reason = resolve_assigned_user(assigned_user_raw, users_by_username)

        account_type = get_cell(row, mapping.account_type) or (defaults.fallback_account_type or '')
        city_login = get_cell(row, mapping.city_login) or None
        two_fa = get_cell(row, mapping.two_fa) or None
        note = get_cell(row, mapping.note) or None
        link_url = get_cell(row, mapping.link_url)
        info_acc = {'link_url': link_url} if link_url else None
        proxy_id = resolve_auto_proxy(db) if defaults.auto_assign_proxy else None

        account = EtsyAccount(
            mail=mail,
            passwd=password,
            status_id=status.id,
            assigned_user_id=assigned_user_id,
            account_type=account_type or None,
            city_login=city_login,
            two_fa=two_fa,
            note=note,
            info_acc=info_acc,
            proxy_id=proxy_id,
        )
        db.add(account)

        try:
            db.commit()
            created_count += 1
            results.append(
                AccountImportResult(
                    row_index=row_index,
                    mail=mail,
                    action='created',
                    reason=reason,
                    assigned_username=assigned_username,
                    status_label=status.label,
                )
            )
        except IntegrityError:
            db.rollback()
            skipped_count += 1
            results.append(AccountImportResult(row_index=row_index, mail=mail, action='skipped', reason='mail_exists'))
        except Exception:
            db.rollback()
            error_count += 1
            results.append(AccountImportResult(row_index=row_index, mail=mail, action='error', reason='unexpected_error'))

    return AccountImportResponse(
        total_rows=len(payload.rows),
        created_count=created_count,
        skipped_count=skipped_count,
        error_count=error_count,
        results=results,
    )
