from app.models.account import EtsyAccount
from app.schemas.account import AccountOut


def build_proxy_string(host: str | None, port: int | None, username: str | None, password: str | None) -> str | None:
    if not host or not port:
        return None
    if username and password:
        return f'{host}:{port}:{username}:{password}'
    return f'{host}:{port}'


def account_to_schema(account: EtsyAccount) -> AccountOut:
    status = account.status
    assigned_user = account.assigned_user
    proxy = account.proxy

    return AccountOut(
        id=account.id,
        mail=account.mail,
        password=account.passwd,
        account_type=account.account_type,
        info_acc=account.info_acc,
        city_login=account.city_login,
        two_fa=account.two_fa,
        note=account.note,
        status_id=account.status_id,
        status_key=status.key if status else None,
        status_label=status.label if status else None,
        assigned_user_id=account.assigned_user_id,
        assigned_username=assigned_user.username if assigned_user else None,
        proxy_id=account.proxy_id,
        proxy_host=proxy.host if proxy else None,
        proxy_port=proxy.port if proxy else None,
        proxy_username=proxy.username if proxy else None,
        proxy_password=proxy.password if proxy else None,
        proxy_string=build_proxy_string(
            proxy.host if proxy else None,
            proxy.port if proxy else None,
            proxy.username if proxy else None,
            proxy.password if proxy else None,
        ),
        created_at=account.created_at,
        updated_at=account.updated_at,
    )
