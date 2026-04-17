from pydantic import BaseModel
from typing import Optional


# --- Search ---

class SearchResult(BaseModel):
    code: str
    name: str
    market: str


# --- Stock Info ---

class StockInfo(BaseModel):
    code: str
    name: str
    market: str
    industry: Optional[str] = None
    total_market_cap: Optional[float] = None
    circulating_market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    pb_ratio: Optional[float] = None
    extra: Optional[dict] = None


# --- Price ---

class PriceData(BaseModel):
    date: str
    open: float
    close: float
    high: float
    low: float
    volume: float
    turnover: Optional[float] = None
    amplitude: Optional[float] = None
    change_pct: Optional[float] = None
    change_amount: Optional[float] = None
    turnover_rate: Optional[float] = None


class PriceResponse(BaseModel):
    code: str
    market: str
    period: str
    data: list[PriceData]


# --- Income Statement ---

class IncomeData(BaseModel):
    report_date: str
    revenue: Optional[float] = None
    revenue_yoy: Optional[float] = None
    net_profit: Optional[float] = None
    net_profit_yoy: Optional[float] = None
    gross_margin: Optional[float] = None
    net_margin: Optional[float] = None


class IncomeResponse(BaseModel):
    code: str
    data: list[IncomeData]


# --- Balance Sheet ---

class BalanceData(BaseModel):
    report_date: str
    total_assets: Optional[float] = None
    total_liabilities: Optional[float] = None
    total_equity: Optional[float] = None
    debt_ratio: Optional[float] = None


class BalanceResponse(BaseModel):
    code: str
    data: list[BalanceData]


# --- Technical Analysis ---

class MACDData(BaseModel):
    date: str
    dif: Optional[float] = None
    dea: Optional[float] = None
    macd: Optional[float] = None


class TrendData(BaseModel):
    date: str
    ma5: Optional[float] = None
    ma10: Optional[float] = None
    ma20: Optional[float] = None
    ma60: Optional[float] = None
    close: Optional[float] = None


class InstitutionalData(BaseModel):
    date: str
    main_net_inflow: Optional[float] = None
    main_net_inflow_pct: Optional[float] = None
    super_large_net_inflow: Optional[float] = None
    large_net_inflow: Optional[float] = None
    medium_net_inflow: Optional[float] = None
    small_net_inflow: Optional[float] = None


class TechnicalResponse(BaseModel):
    code: str
    macd: list[MACDData] = []
    trend: list[TrendData] = []
    fund_flow: list[InstitutionalData] = []


# --- Volume ---

class VolumeResponse(BaseModel):
    code: str
    data: list[dict]


# --- News ---

class NewsItem(BaseModel):
    title: str
    url: Optional[str] = None
    source: Optional[str] = None
    publish_time: Optional[str] = None
    content: Optional[str] = None


class NewsResponse(BaseModel):
    code: str
    data: list[NewsItem]


# --- Recommendation ---

class RecommendationFactor(BaseModel):
    factor: str
    direction: str  # 'buy' | 'sell' | 'neutral'
    weight: float
    score: float


class RecommendationResponse(BaseModel):
    code: str
    action: str  # 'buy' | 'sell' | 'hold'
    confidence: float
    score: float
    reasons: list[RecommendationFactor]
    summary: str


# --- Rating ---

class TargetPrice(BaseModel):
    low: Optional[float] = None
    mid: Optional[float] = None
    high: Optional[float] = None


class PillarScore(BaseModel):
    score: int
    details: str


class RatingBreakdown(BaseModel):
    profitability: PillarScore
    growth: PillarScore
    financial_health: PillarScore
    valuation: PillarScore
    market_sentiment: PillarScore


class RatingResponse(BaseModel):
    code: str
    rating: str  # 'A' | 'B' | 'C' | 'D' | 'F'
    score: int
    target_price: TargetPrice
    current_price: Optional[float] = None
    upside_pct: Optional[float] = None
    breakdown: RatingBreakdown


# --- Heatmap ---

class HeatmapSector(BaseModel):
    name: str
    change_pct: float
    leader: Optional[str] = None
    leader_change_pct: Optional[float] = None
    stocks: Optional[list[dict]] = None


class HeatmapResponse(BaseModel):
    data: list[HeatmapSector]
