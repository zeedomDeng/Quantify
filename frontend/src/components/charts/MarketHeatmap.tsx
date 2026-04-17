import React, { useMemo } from 'react';
import { Spin, Empty } from 'antd';
import ReactECharts from 'echarts-for-react';
import { useQuery } from '@tanstack/react-query';
import { getHeatmapData } from '../../api/market';
import type { HeatmapSector } from '../../types/stock';
import type { EChartsOption } from 'echarts';

interface MarketHeatmapProps {
  market?: string;
  boardType?: string;
}

/**
 * Interpolate color between green (negative) and red (positive)
 * Chinese market convention: red = up, green = down
 */
function getChangeColor(changePct: number): string {
  const clamped = Math.max(-5, Math.min(5, changePct));
  if (clamped >= 0) {
    // Positive: shades of red (brighter red = higher change)
    const intensity = Math.min(1, clamped / 5);
    const r = Math.round(180 + 75 * intensity);
    const g = Math.round(80 * (1 - intensity));
    const b = Math.round(60 * (1 - intensity));
    return `rgb(${r},${g},${b})`;
  } else {
    // Negative: shades of green (brighter green = more negative)
    const intensity = Math.min(1, Math.abs(clamped) / 5);
    const r = Math.round(80 * (1 - intensity));
    const g = Math.round(160 + 60 * intensity);
    const b = Math.round(80 * (1 - intensity));
    return `rgb(${r},${g},${b})`;
  }
}

const MarketHeatmap: React.FC<MarketHeatmapProps> = ({
  market = 'a',
  boardType = 'industry',
}) => {
  const { data: heatmapData, isLoading } = useQuery({
    queryKey: ['heatmap', market, boardType],
    queryFn: () => getHeatmapData(market, boardType),
    refetchInterval: 60000, // auto-refresh every 60 seconds
  });

  const option = useMemo<EChartsOption>(() => {
    const sectors = heatmapData?.data ?? [];
    if (sectors.length === 0) return {};

    // Build treemap data
    const buildTreeData = (items: HeatmapSector[]): any[] => {
      return items.map((sector) => ({
        name: sector.name,
        value: Math.max(Math.abs(sector.change_pct), 0.1), // Use absolute change_pct for sizing
        changePct: sector.change_pct,
        leader: sector.leader,
        leaderChangePct: sector.leader_change_pct,
        itemStyle: {
          color: getChangeColor(sector.change_pct),
          borderColor: '#fff',
          borderWidth: 1,
        },
      }));
    };

    const treeData = buildTreeData(sectors);

    return {
      tooltip: {
        formatter: (params: any) => {
          const data = params.data;
          if (!data) return '';
          const changePct = data.changePct ?? 0;
          const sign = changePct >= 0 ? '+' : '';
          const color = changePct >= 0 ? '#ef5350' : '#26a69a';
          let html = `
            <div style="font-weight:bold;margin-bottom:4px;font-size:14px">${data.name}</div>
            <div>
              涨跌幅: <span style="color:${color};font-weight:bold">${sign}${changePct.toFixed(2)}%</span>
            </div>`;
          if (data.leader) {
            const leaderSign = (data.leaderChangePct ?? 0) >= 0 ? '+' : '';
            html += `<div style="margin-top:4px;font-size:12px">领涨: ${data.leader} ${leaderSign}${(data.leaderChangePct ?? 0).toFixed(2)}%</div>`;
          }
          return html;
        },
      },
      series: [
        {
          type: 'treemap',
          data: treeData,
          width: '100%',
          height: '100%',
          roam: false,
          nodeClick: false,
          breadcrumb: {
            show: true,
            top: 'bottom',
            left: 'center',
            itemStyle: {
              color: '#f5f5f5',
              borderColor: '#ddd',
              textStyle: { color: '#333', fontSize: 12 },
            },
          },
          label: {
            show: true,
            formatter: (params: any) => {
              const changePct = params.data?.changePct ?? 0;
              const sign = changePct >= 0 ? '+' : '';
              return `{name|${params.name}}\n{pct|${sign}${changePct.toFixed(2)}%}`;
            },
            rich: {
              name: {
                fontSize: 13,
                fontWeight: 'bold',
                color: '#fff',
                lineHeight: 20,
                textShadowColor: 'rgba(0,0,0,0.3)',
                textShadowBlur: 2,
              },
              pct: {
                fontSize: 11,
                color: 'rgba(255,255,255,0.9)',
                lineHeight: 16,
              },
            },
            align: 'center',
            verticalAlign: 'middle',
          },
          upperLabel: {
            show: false,
          },
          levels: [
            {
              itemStyle: {
                borderColor: '#fff',
                borderWidth: 2,
                gapWidth: 2,
              },
            },
            {
              itemStyle: {
                borderColor: 'rgba(255,255,255,0.5)',
                borderWidth: 1,
                gapWidth: 1,
              },
              label: {
                show: true,
              },
            },
          ],
          itemStyle: {
            borderColor: '#fff',
            borderWidth: 1,
          },
        },
      ],
    };
  }, [heatmapData]);

  const hasData = (heatmapData?.data?.length ?? 0) > 0;

  if (isLoading) {
    return (
      <div style={{ height: '100%', minHeight: 500, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <Spin tip="加载热力图..." size="large" />
      </div>
    );
  }

  if (!hasData) {
    return (
      <div style={{ height: '100%', minHeight: 500, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
        <Empty description="暂无市场数据" />
      </div>
    );
  }

  return (
    <ReactECharts
      option={option}
      style={{ height: '100%', minHeight: 500, width: '100%' }}
      notMerge
      lazyUpdate
    />
  );
};

export default MarketHeatmap;
