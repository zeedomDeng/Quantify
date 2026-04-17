import apiClient from './client';
import type { SearchResult } from '../types/stock';

export async function searchStocks(
  query: string,
  market: string = 'a',
): Promise<SearchResult[]> {
  const response = await apiClient.get<SearchResult[]>('/search', {
    params: { q: query, market },
  });
  return response.data;
}
