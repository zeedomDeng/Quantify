import apiClient from './client';
import type { IncomeResponse, BalanceResponse } from '../types/stock';

export async function getFinancialIncome(
  symbol: string,
  market: string = 'a',
  freq: string = 'yearly',
): Promise<IncomeResponse> {
  const response = await apiClient.get<IncomeResponse>(
    `/stock/${symbol}/financial/income`,
    {
      params: { market, freq },
    },
  );
  return response.data;
}

export async function getBalanceSheet(
  symbol: string,
  market: string = 'a',
  freq: string = 'yearly',
): Promise<BalanceResponse> {
  const response = await apiClient.get<BalanceResponse>(
    `/stock/${symbol}/financial/balance`,
    {
      params: { market, freq },
    },
  );
  return response.data;
}
