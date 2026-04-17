import apiClient from './client';
import type { HeatmapResponse } from '../types/stock';

export async function getHeatmapData(
  market: string = 'a',
  type: string = 'industry',
): Promise<HeatmapResponse> {
  const response = await apiClient.get<HeatmapResponse>('/market/heatmap', {
    params: { market, type },
  });
  return response.data;
}
