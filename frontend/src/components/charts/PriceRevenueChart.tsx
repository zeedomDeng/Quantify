import React, { useMemo } from 'react';
import { Card, Spin, Empty } from 'antd';
import ReactECharts from 'echarts-for-react';
import { useQuery } from '@tanstack/react-query';
import { getStockPrice } from '../../api/stock';
import { getFinancialIncome } from '../../api/financial';
import useStockStore from '../../store/stockStore';
import { formatNumber } from '../../utils/formatters';
const PriceRevenueChart: React.FC = () => {
  const {
    selectedSymbol,
    selectedMarket,
    priceTimeDimension,
    financialFreq,
  } = useStockStore();

  const {
    data: priceData,
    isLoading: priceLoading,
  } = useQuery({
    queryKey: ['stockPrice', selectedSymbol, selectedMarket, priceTimeDimension],
    queryFn: () => getStockPrice(selectedSymbol, selectedMarket, priceTimeDimension),
    enabled: !!selectedSymbol,
  });

  const {
    data: incomeData,
    isLoading: incomeLoading,
  } = useQuery({
    queryKey: ['financialIncome', selectedSymbol, selectedMarket, financialFreq],
    queryFn: () => getFinancialIncome(selectedSymbol, selectedMarket, financialFreq),
    enabled: !!selectedSymbol,
  });

  const option = useMemo(() => {
    const prices = priceData?.data ?? [];
    const incomes = incomeData?.data ?? [];

    if (prices.length === 0) {
      return {};
    }

    // Build date arrays
    const priceDates = prices.map((p) => p.date);

    // Build income lookup by report_date for alignment
    const incomeMap = new Map(incomes.map((i) => [i.report_date, i]));

    // Revenue and net profit aligned to priceDates (show on closest date or skip)
    // Since financial data is quarterly/yearly and price data is daily/weekly/monthly,
    // we add financial dates as markers on the chart
    const financialDates = incomes.map((i) => i.report_date);

    // Combine all dates for a unified xAxis is complex; instead use two separate xAxes
    // Or overlay financial data using markPoints. Better approach: use a single unified timeline.
    // We'll merge all unique dates and sort them.
    const allDatesSet = new Set([...priceDates, ...financialDates]);
    const allDates = Array.from(allDatesSet).sort();

    // Rebuild aligned data arrays
    const priceMap = new Map(prices.map((p) => [p.date, p]));

    const alignedCandlestick = allDates.map((d) => {
      const p = priceMap.get(d);
      return p ? [p.open, p.close, p.low, p.high] : '-';
    });

    const alignedVolume = allDates.map((d) => {
      const p = priceMap.get(d);
      return p ? p.volume : '-';
    });

    const alignedVolumeColors = allDates.map((d) => {
      const p = priceMap.get(d);
      if (!p) return '#999';
      return p.close >= p.open ? '#ef5350' : '#26a69a';
    });

    const alignedRevenue = allDates.map((d) => {
      const inc = incomeMap.get(d);
      return inc?.revenue ?? '-';
    });

    const alignedNetProfit = allDates.map((d) => {
      const inc = incomeMap.get(d);
      return inc?.net_profit ?? '-';
    });

    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: {
          type: 'cross',
        },
        formatter: (params: any) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const date = params[0].axisValue;
          let html = `<div style="font-weight:bold;margin-bottom:4px">${date}</div>`;
          for (const p of params) {
            if (p.seriesName === 'K线' && p.data !== '-') {
              const d = p.data;
              html += `开: ${d[1]}<br/>收: ${d[2]}<br/>低: ${d[3]}<br/>高: ${d[4]}<br/>`;
            } else if (p.seriesName === '成交量' && p.data !== '-') {
              html += `成交量: ${formatNumber(p.data)}<br/>`;
            } else if (p.seriesName === '营收' && p.data !== '-') {
              html += `营收: ${formatNumber(p.data)}<br/>`;
            } else if (p.seriesName === '净利润' && p.data !== '-') {
              html += `净利润: ${formatNumber(p.data)}<br/>`;
            }
          }
          return html;
        },
      },
      legend: {
        data: ['K线', '营收', '净利润', '成交量'],
        top: 0,
        textStyle: { fontSize: 12 },
      },
      grid: [
        {
          // Main candlestick + financial area
          left: '8%',
          right: '8%',
          top: 40,
          height: '55%',
        },
        {
          // Volume area
          left: '8%',
          right: '8%',
          top: '78%',
          height: '16%',
        },
      ],
      xAxis: [
        {
          type: 'category',
          data: allDates,
          gridIndex: 0,
          axisLabel: { show: false },
          axisTick: { show: false },
          axisLine: { lineStyle: { color: '#ccc' } },
          splitLine: { show: false },
          boundaryGap: true,
          axisPointer: { label: { show: false } },
        },
        {
          type: 'category',
          data: allDates,
          gridIndex: 1,
          axisLabel: {
            fontSize: 10,
            color: '#999',
            formatter: (v: string) => {
              // Show abbreviated dates
              return v.length >= 10 ? v.substring(0, 10) : v;
            },
          },
          axisTick: { show: false },
          axisLine: { lineStyle: { color: '#ccc' } },
          splitLine: { show: false },
          boundaryGap: true,
        },
      ],
      yAxis: [
        {
          // Left Y-axis: price
          type: 'value',
          gridIndex: 0,
          position: 'left',
          name: '股价',
          nameTextStyle: { fontSize: 11, color: '#666' },
          splitLine: { lineStyle: { color: '#f0f0f0' } },
          axisLabel: {
            fontSize: 11,
            formatter: (v: number) => v.toFixed(2),
          },
        },
        {
          // Right Y-axis: financial data
          type: 'value',
          gridIndex: 0,
          position: 'right',
          name: '财务(元)',
          nameTextStyle: { fontSize: 11, color: '#666' },
          splitLine: { show: false },
          axisLabel: {
            fontSize: 11,
            formatter: (v: number) => formatNumber(v),
          },
        },
        {
          // Volume Y-axis
          type: 'value',
          gridIndex: 1,
          position: 'left',
          splitLine: { show: false },
          axisLabel: {
            fontSize: 10,
            formatter: (v: number) => formatNumber(v),
          },
        },
      ],
      dataZoom: [
        {
          type: 'slider',
          xAxisIndex: [0, 1],
          bottom: 4,
          height: 20,
          start: Math.max(0, 100 - Math.min(100, (120 / allDates.length) * 100)),
          end: 100,
          borderColor: '#ddd',
          textStyle: { fontSize: 10 },
        },
        {
          type: 'inside',
          xAxisIndex: [0, 1],
          start: Math.max(0, 100 - Math.min(100, (120 / allDates.length) * 100)),
          end: 100,
        },
      ],
      series: [
        {
          name: 'K线',
          type: 'candlestick',
          data: alignedCandlestick,
          xAxisIndex: 0,
          yAxisIndex: 0,
          itemStyle: {
            color: '#ef5350',        // up body (close > open) - red
            color0: '#26a69a',       // down body (close < open) - green
            borderColor: '#ef5350',
            borderColor0: '#26a69a',
          },
        },
        {
          name: '营收',
          type: 'bar',
          data: alignedRevenue,
          xAxisIndex: 0,
          yAxisIndex: 1,
          barWidth: 16,
          itemStyle: {
            color: 'rgba(54, 162, 235, 0.7)',
            borderRadius: [2, 2, 0, 0],
          },
        },
        {
          name: '净利润',
          type: 'line',
          data: alignedNetProfit,
          xAxisIndex: 0,
          yAxisIndex: 1,
          smooth: true,
          symbol: 'circle',
          symbolSize: 6,
          lineStyle: { width: 2, color: '#ff9800' },
          itemStyle: { color: '#ff9800' },
          connectNulls: true,
        },
        {
          name: '成交量',
          type: 'bar',
          data: alignedVolume,
          xAxisIndex: 1,
          yAxisIndex: 2,
          itemStyle: {
            color: (params: any) => {
              const idx = params.dataIndex;
              return alignedVolumeColors[idx] || '#999';
            },
          },
        },
      ],
    };
  }, [priceData, incomeData]);

  const isLoading = priceLoading || incomeLoading;
  const hasData = (priceData?.data?.length ?? 0) > 0;

  return (
    <Card title="营收利润股价走势" size="small">
      {!selectedSymbol ? (
        <div style={{ height: 400, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="请先选择股票" />
        </div>
      ) : isLoading ? (
        <div style={{ height: 400, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      ) : !hasData ? (
        <div style={{ height: 400, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="暂无数据" />
        </div>
      ) : (
        <ReactECharts
          option={option}
          style={{ height: 400, width: '100%' }}
          notMerge
          lazyUpdate
        />
      )}
    </Card>
  );
};

export default PriceRevenueChart;
