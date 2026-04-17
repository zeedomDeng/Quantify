import apiClient from './client';
import type { NewsResponse } from '../types/stock';

export async function getStockNews(
  symbol: string,
  market: string = 'a',
  limit: number = 20,
): Promise<NewsResponse> {
  const response = await apiClient.get<NewsResponse>(
    `/stock/${symbol}/news`,
    {
      params: { market, limit },
    },
  );
  return response.data;
}
