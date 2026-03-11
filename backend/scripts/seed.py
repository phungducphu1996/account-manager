import os

from sqlalchemy import select

from app.db import base as _base  # noqa: F401
from app.db.session import SessionLocal
from app.models.status_option import StatusOption
from app.models.user import User
from app.services.security import hash_password

DEFAULT_STATUSES = [
    {'key': 'alive', 'label': 'Alive', 'color': 'green'},
    {'key': 'dead', 'label': 'Dead', 'color': 'red'},
    {'key': 'enrolled', 'label': 'Enrolled', 'color': 'blue'},
]


def run() -> None:
    db = SessionLocal()
    try:
        for status in DEFAULT_STATUSES:
            existing = db.scalar(select(StatusOption).where(StatusOption.key == status['key']))
            if not existing:
                db.add(StatusOption(**status))

        admin_username = os.getenv('ADMIN_USERNAME')
        admin_password = os.getenv('ADMIN_PASSWORD')
        if admin_username and admin_password:
            existing_admin = db.scalar(select(User).where(User.username == admin_username))
            if not existing_admin:
                db.add(
                    User(
                        username=admin_username,
                        password_hash=hash_password(admin_password),
                        role='admin',
                        is_active=True,
                    )
                )

        db.commit()
        print('Seed completed.')
    finally:
        db.close()


if __name__ == '__main__':
    run()
