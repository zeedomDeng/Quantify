from pydantic import BaseModel


class CacheTTL(BaseModel):
    stock_list: int = 1800
    price_daily: int = 60
    price_other: int = 3600
    financial: int = 21600
    news: int = 600
    heatmap: int = 60
    analysis: int = 300


class Settings(BaseModel):
    api_port: int = 17995
    cors_origins: list[str] = ["http://localhost:5173"]
    cache_ttl: CacheTTL = CacheTTL()


settings = Settings()
