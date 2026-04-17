import { create } from 'zustand';

export type PriceTimeDimension = 'daily' | 'weekly' | 'monthly';
export type FinancialFreq = 'yearly' | 'quarterly';

interface StockState {
  selectedSymbol: string;
  selectedMarket: string;
  stockName: string;
  priceTimeDimension: PriceTimeDimension;
  financialFreq: FinancialFreq;
  analysisDays: number;

  setStock: (symbol: string, market: string, name: string) => void;
  setMarket: (market: string) => void;
  setPriceTimeDimension: (dimension: PriceTimeDimension) => void;
  setFinancialFreq: (freq: FinancialFreq) => void;
  setAnalysisDays: (days: number) => void;
}

const useStockStore = create<StockState>((set) => ({
  selectedSymbol: '',
  selectedMarket: 'a',
  stockName: '',
  priceTimeDimension: 'daily',
  financialFreq: 'yearly',
  analysisDays: 120,

  setStock: (symbol, market, name) =>
    set({ selectedSymbol: symbol, selectedMarket: market, stockName: name }),

  setMarket: (market) => set({ selectedMarket: market }),

  setPriceTimeDimension: (dimension) =>
    set({ priceTimeDimension: dimension }),

  setFinancialFreq: (freq) => set({ financialFreq: freq }),

  setAnalysisDays: (days) => set({ analysisDays: days }),
}));

export default useStockStore;
