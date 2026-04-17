import apiClient from './client';
import type { PriceResponse, StockInfo } from '../types/stock';

export async function getStockPrice(
  symbol: string,
  market: string = 'a',
  period: string = 'daily',
  startDate?: string,
  endDate?: string,
  adjust: string = 'qfq',
): Promise<PriceResponse> {
  const response = await apiClient.get<PriceResponse>(
    `/stock/${symbol}/price`,
    {
      params: {
        market,
        period,
        start_date: startDate,
        end_date: endDate,
        adjust,
      },
    },
  );
  return response.data;
}

export async function getStockInfo(
  symbol: string,
  market: string = 'a',
): Promise<StockInfo> {
  const response = await apiClient.get<StockInfo>(
    `/stock/${symbol}/info`,
    {
      params: { market },
    },
  );
  return response.data;
}
