import json
from functools import lru_cache
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', env_file_encoding='utf-8', extra='ignore')

    app_name: str = 'Etsy Account Manager API'
    app_env: str = 'dev'
    debug: bool = False
    api_v1_prefix: str = '/api/v1'

    database_url: str
    jwt_secret: str
    jwt_algorithm: str = 'HS256'
    access_token_expire_minutes: int = 60 * 8

    supabase_url: str = ''
    supabase_key: str = ''

    cors_origins: str = 'http://localhost:5173'

    @property
    def sqlalchemy_database_url(self) -> str:
        url = self.database_url.strip().strip('\'"')

        # Handle common copy/paste typo: accidental backtick in scheme.
        if '://' in url:
            scheme, rest = url.split('://', 1)
            url = f"{scheme.replace('`', '')}://{rest}"

        if url.startswith('postgresql://'):
            url = url.replace('postgresql://', 'postgresql+psycopg2://', 1)

        parsed = urlparse(url)
        if not parsed.query:
            return url

        filtered_query = [
            (key, value)
            for key, value in parse_qsl(parsed.query, keep_blank_values=True)
            if key.lower() != 'pgbouncer'
        ]
        return urlunparse(parsed._replace(query=urlencode(filtered_query)))

    @property
    def cors_origins_list(self) -> list[str]:
        value = self.cors_origins.strip()
        if not value:
            return []
        if value.startswith('['):
            try:
                parsed = json.loads(value)
                if isinstance(parsed, list):
                    return [str(item).strip() for item in parsed if str(item).strip()]
            except json.JSONDecodeError:
                pass
        return [item.strip() for item in value.split(',') if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
