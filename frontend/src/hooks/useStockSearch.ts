import { useState, useEffect, useRef } from 'react';
import { useQuery } from '@tanstack/react-query';
import { searchStocks } from '../api/search';
import type { SearchResult } from '../types/stock';

export function useStockSearch(market: string = 'a') {
  const [searchText, setSearchText] = useState('');
  const [debouncedText, setDebouncedText] = useState('');
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (timerRef.current) {
      clearTimeout(timerRef.current);
    }
    timerRef.current = setTimeout(() => {
      setDebouncedText(searchText);
    }, 300);

    return () => {
      if (timerRef.current) {
        clearTimeout(timerRef.current);
      }
    };
  }, [searchText]);

  const {
    data: results = [],
    isLoading,
    isFetching,
  } = useQuery<SearchResult[]>({
    queryKey: ['stockSearch', debouncedText, market],
    queryFn: () => searchStocks(debouncedText, market),
    enabled: debouncedText.length >= 1,
    staleTime: 60 * 1000,
  });

  return {
    searchText,
    setSearchText,
    results,
    isLoading: isLoading || isFetching,
  };
}
