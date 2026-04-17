/** Search result item */
export interface SearchResult {
  code: string;
  name: string;
  market: string;
}

/** Basic stock info */
export interface StockInfo {
  code: string;
  name: string;
  market: string;
  industry?: string;
  total_market_cap?: number;
  circulating_market_cap?: number;
  pe_ratio?: number;
  pb_ratio?: number;
  extra?: Record<string, unknown>;
}

/** Price data point */
export interface PriceData {
  date: string;
  open: number;
  high: number;
  low: number;
  close: number;
  volume: number;
  turnover?: number;
  amplitude?: number;
  change_pct?: number;
  change_amount?: number;
  turnover_rate?: number;
}

/** Price API response */
export interface PriceResponse {
  code: string;
  market: string;
  period: string;
  data: PriceData[];
}

/** Income statement data */
export interface IncomeData {
  report_date: string;
  revenue?: number;
  revenue_yoy?: number;
  net_profit?: number;
  net_profit_yoy?: number;
  gross_margin?: number;
  net_margin?: number;
}

/** Income API response */
export interface IncomeResponse {
  code: string;
  data: IncomeData[];
}

/** Balance sheet data */
export interface BalanceData {
  report_date: string;
  total_assets?: number;
  total_liabilities?: number;
  total_equity?: number;
  debt_ratio?: number;
}

/** Balance sheet API response */
export interface BalanceResponse {
  code: string;
  data: BalanceData[];
}

/** MACD indicator data */
export interface MACDData {
  date: string;
  dif?: number;
  dea?: number;
  macd?: number;
}

/** Trend indicator data */
export interface TrendData {
  date: string;
  ma5?: number;
  ma10?: number;
  ma20?: number;
  ma60?: number;
  close?: number;
}

/** Fund flow / institutional activity data */
export interface InstitutionalData {
  date: string;
  main_net_inflow?: number;
  main_net_inflow_pct?: number;
  super_large_net_inflow?: number;
  large_net_inflow?: number;
  medium_net_inflow?: number;
  small_net_inflow?: number;
}

/** Technical analysis API response */
export interface TechnicalResponse {
  code: string;
  macd: MACDData[];
  trend: TrendData[];
  fund_flow: InstitutionalData[];
}

/** Volume analysis API response */
export interface VolumeResponse {
  code: string;
  data: any[];
}

/** News item */
export interface NewsItem {
  title: string;
  url?: string;
  source?: string;
  publish_time?: string;
  content?: string;
}

/** News API response */
export interface NewsResponse {
  code: string;
  data: NewsItem[];
}

/** Recommendation factor */
export interface RecommendationFactor {
  factor: string;
  direction: string;
  weight: number;
  score: number;
}

/** Recommendation API response */
export interface RecommendationResponse {
  code: string;
  action: 'buy' | 'sell' | 'hold';
  confidence: number;
  score: number;
  reasons: RecommendationFactor[];
  summary: string;
}

/** Rating breakdown pillar */
export interface RatingPillar {
  score: number;
  details: string;
}

/** Rating API response */
export interface RatingResponse {
  code: string;
  rating: 'A' | 'B' | 'C' | 'D' | 'F';
  score: number;
  target_price: {
    low?: number;
    mid?: number;
    high?: number;
  };
  current_price?: number;
  upside_pct?: number;
  breakdown: {
    profitability: RatingPillar;
    growth: RatingPillar;
    financial_health: RatingPillar;
    valuation: RatingPillar;
    market_sentiment: RatingPillar;
  };
}

/** Heatmap sector data */
export interface HeatmapSector {
  name: string;
  change_pct: number;
  leader?: string;
  leader_change_pct?: number;
  stocks?: unknown[];
}

/** Heatmap API response */
export interface HeatmapResponse {
  data: HeatmapSector[];
}
