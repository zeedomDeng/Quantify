import apiClient from './client';
import type {
  TechnicalResponse,
  VolumeResponse,
  RecommendationResponse,
  RatingResponse,
} from '../types/stock';

export async function getTechnical(
  symbol: string,
  market: string = 'a',
  days: number = 120,
): Promise<TechnicalResponse> {
  const response = await apiClient.get<TechnicalResponse>(
    `/stock/${symbol}/analysis/technical`,
    {
      params: { market, days },
    },
  );
  return response.data;
}

export async function getVolume(
  symbol: string,
  market: string = 'a',
  days: number = 60,
): Promise<VolumeResponse> {
  const response = await apiClient.get<VolumeResponse>(
    `/stock/${symbol}/analysis/volume`,
    {
      params: { market, days },
    },
  );
  return response.data;
}

export async function getRecommendation(
  symbol: string,
  market: string = 'a',
): Promise<RecommendationResponse> {
  const response = await apiClient.get<RecommendationResponse>(
    `/stock/${symbol}/analysis/recommendation`,
    {
      params: { market },
    },
  );
  return response.data;
}

export async function getRating(
  symbol: string,
  market: string = 'a',
): Promise<RatingResponse> {
  const response = await apiClient.get<RatingResponse>(
    `/stock/${symbol}/analysis/rating`,
    {
      params: { market },
    },
  );
  return response.data;
}
