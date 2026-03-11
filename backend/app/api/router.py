from fastapi import APIRouter

from app.api import accounts, auth, me, proxies, reports, status_options, users

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(me.router)
api_router.include_router(accounts.router)
api_router.include_router(users.router)
api_router.include_router(proxies.router)
api_router.include_router(status_options.router)
api_router.include_router(reports.router)
