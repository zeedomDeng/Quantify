import React, { useMemo } from 'react';
import { Card, Spin, Empty } from 'antd';
import ReactECharts from 'echarts-for-react';
import { useQuery } from '@tanstack/react-query';
import { getBalanceSheet } from '../../api/financial';
import useStockStore from '../../store/stockStore';
import { formatNumber } from '../../utils/formatters';
import type { EChartsOption } from 'echarts';

const FinancialBarChart: React.FC = () => {
  const {
    selectedSymbol,
    selectedMarket,
    financialFreq,
  } = useStockStore();

  const { data: balanceData, isLoading } = useQuery({
    queryKey: ['balanceSheet', selectedSymbol, selectedMarket, financialFreq],
    queryFn: () => getBalanceSheet(selectedSymbol, selectedMarket, financialFreq),
    enabled: !!selectedSymbol,
  });

  const option = useMemo<EChartsOption>(() => {
    const items = balanceData?.data ?? [];
    if (items.length === 0) return {};

    // Sort by report_date ascending
    const sorted = [...items].sort(
      (a, b) => new Date(a.report_date).getTime() - new Date(b.report_date).getTime(),
    );

    const dates = sorted.map((d) => d.report_date);

    // Balance sheet breakdown
    const totalAssetsData = sorted.map((d) => d.total_assets ?? 0);
    const liabilitiesData = sorted.map((d) => d.total_liabilities ?? 0);
    const equityData = sorted.map((d) => d.total_equity ?? 0);
    return {
      tooltip: {
        trigger: 'axis',
        axisPointer: { type: 'shadow' },
        formatter: (params: any) => {
          if (!Array.isArray(params) || params.length === 0) return '';
          const date = params[0].axisValue;
          let html = `<div style="font-weight:bold;margin-bottom:4px">${date}</div>`;
          for (const p of params) {
            if (p.data === undefined || p.data === null) continue;
            const marker = p.marker;
            html += `${marker} ${p.seriesName}: ${formatNumber(p.data)}<br/>`;
          }
          return html;
        },
      },
      legend: {
        data: ['总资产', '总负债', '股东权益'],
        top: 0,
        textStyle: { fontSize: 11 },
        type: 'scroll',
      },
      grid: {
        left: '4%',
        right: '4%',
        bottom: '10%',
        top: 40,
        containLabel: true,
      },
      xAxis: {
        type: 'category',
        data: dates,
        axisLabel: {
          fontSize: 11,
          rotate: dates.length > 8 ? 30 : 0,
          formatter: (v: string) => (v.length >= 10 ? v.substring(0, 10) : v),
        },
        axisTick: { alignWithLabel: true },
      },
      yAxis: {
        type: 'value',
        name: '金额(元)',
        nameTextStyle: { fontSize: 11, color: '#666' },
        axisLabel: {
          fontSize: 11,
          formatter: (v: number) => formatNumber(v),
        },
        splitLine: { lineStyle: { color: '#f0f0f0' } },
      },
      series: [
        {
          name: '总资产',
          type: 'bar',
          data: totalAssetsData,
          itemStyle: { color: '#4fc3f7', borderRadius: [2, 2, 0, 0] },
          emphasis: { focus: 'series' },
        },
        {
          name: '总负债',
          type: 'bar',
          data: liabilitiesData,
          itemStyle: { color: '#ef5350', borderRadius: [2, 2, 0, 0] },
          emphasis: { focus: 'series' },
        },
        {
          name: '股东权益',
          type: 'bar',
          data: equityData,
          itemStyle: { color: '#ffa726', borderRadius: [2, 2, 0, 0] },
          emphasis: { focus: 'series' },
        },
      ],
    };
  }, [balanceData]);

  const hasData = (balanceData?.data?.length ?? 0) > 0;

  return (
    <Card title="财务数据 - 资产负债" size="small">
      {!selectedSymbol ? (
        <div style={{ height: 360, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="请先选择股票" />
        </div>
      ) : isLoading ? (
        <div style={{ height: 360, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      ) : !hasData ? (
        <div style={{ height: 360, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="暂无数据" />
        </div>
      ) : (
        <ReactECharts
          option={option}
          style={{ height: 360, width: '100%' }}
          notMerge
          lazyUpdate
        />
      )}
    </Card>
  );
};

export default FinancialBarChart;
