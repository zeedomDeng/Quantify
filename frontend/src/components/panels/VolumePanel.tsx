import React, { useMemo } from 'react';
import { Card, Tag, Statistic, Row, Col, Spin, Empty, Typography } from 'antd';
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { useQuery } from '@tanstack/react-query';
import { getVolume } from '../../api/analysis';
import useStockStore from '../../store/stockStore';
import { formatNumber } from '../../utils/formatters';
import type { VolumeResponse } from '../../types/stock';

const { Text } = Typography;

/* ---------- helper types ---------- */

interface VolumeStatus {
  label: string;
  color: string;
  icon: React.ReactNode | null;
}

interface PriceDirection {
  label: string;
  color: string;
}

/* ---------- helpers ---------- */

/** Determine volume status by comparing latest volume to 20-day avg */
function getVolumeStatus(data: any[]): VolumeStatus {
  if (!data || data.length === 0) return { label: '正常', color: 'default', icon: null };

  const latest = data[data.length - 1];
  const volumes = data.slice(-20).map((d: any) => d.volume ?? 0).filter((v: number) => v > 0);
  const avg20 = computeAvg(volumes);

  if (avg20 > 0 && (latest.volume ?? 0) > avg20 * 1.3) {
    return { label: '放量', color: 'red', icon: <ArrowUpOutlined /> };
  }
  if (avg20 > 0 && (latest.volume ?? 0) < avg20 * 0.7) {
    return { label: '缩量', color: 'green', icon: <ArrowDownOutlined /> };
  }
  return { label: '正常', color: 'default', icon: null };
}

/** Determine price direction from volume analysis data */
function getPriceDirection(data: any[] | undefined): PriceDirection {
  if (!data || data.length === 0) return { label: '横盘', color: 'default' };

  // Try to extract trend info from the analysis result dict
  const result = data[0];
  if (!result) return { label: '横盘', color: 'default' };

  const trend = (result.volume_trend ?? result.trend ?? '').toString().toLowerCase();
  if (trend.includes('up') || trend.includes('增') || trend.includes('涨')) {
    return { label: '上涨', color: 'red' };
  }
  if (trend.includes('down') || trend.includes('减') || trend.includes('跌')) {
    return { label: '下跌', color: 'green' };
  }
  return { label: '横盘', color: 'default' };
}

/** Build interpretation text */
function buildInterpretation(
  volStatus: VolumeStatus,
  priceDir: PriceDirection,
  volumeRatio: number | undefined,
): string {
  const parts: string[] = [];

  if (volStatus.label === '放量' && priceDir.label === '上涨') {
    parts.push('放量上涨，多方力量较强，短期看多');
  } else if (volStatus.label === '放量' && priceDir.label === '下跌') {
    parts.push('放量下跌，空方力量主导，注意风险');
  } else if (volStatus.label === '缩量' && priceDir.label === '上涨') {
    parts.push('缩量上涨，上涨动能不足，需关注后续量能配合');
  } else if (volStatus.label === '缩量' && priceDir.label === '下跌') {
    parts.push('缩量下跌，抛压减轻，可能接近底部区域');
  } else {
    parts.push('量能表现平稳，市场处于观望状态');
  }

  if (volumeRatio !== undefined) {
    if (volumeRatio > 2) parts.push('量比偏高，交投活跃');
    else if (volumeRatio < 0.5) parts.push('量比偏低，交投清淡');
  }

  return parts.join('。') + '。';
}

function computeAvg(arr: number[]): number {
  if (arr.length === 0) return 0;
  return arr.reduce((a, b) => a + b, 0) / arr.length;
}

/* ---------- chart ---------- */

function getVolumeChartOption(data: any[]) {
  const recent = data.slice(-10);
  const avg20 = computeAvg(data.slice(-20).map((d: any) => d.volume ?? 0));
  const dates = recent.map((d: any) => (d.date ?? '').slice(5)); // MM-DD
  const volumes = recent.map((d: any) => d.volume ?? 0);

  return {
    grid: { top: 8, right: 10, bottom: 20, left: 50 },
    xAxis: {
      type: 'category' as const,
      data: dates,
      axisLabel: { fontSize: 10 },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value' as const,
      axisLabel: {
        fontSize: 10,
        formatter: (v: number) => {
          if (v >= 1e8) return (v / 1e8).toFixed(1) + '亿';
          if (v >= 1e4) return (v / 1e4).toFixed(0) + '万';
          return String(v);
        },
      },
      splitLine: { lineStyle: { type: 'dashed' as const, opacity: 0.3 } },
    },
    tooltip: {
      trigger: 'axis' as const,
      textStyle: { fontSize: 11 },
      formatter: (params: { name: string; value: number }[]) => {
        if (!params || params.length === 0) return '';
        const p = Array.isArray(params) ? params[0] : params;
        const abs = Math.abs(p.value);
        let formatted: string;
        if (abs >= 1e8) formatted = (p.value / 1e8).toFixed(2) + '亿';
        else if (abs >= 1e4) formatted = (p.value / 1e4).toFixed(2) + '万';
        else formatted = p.value.toFixed(0);
        return `${p.name}<br/>成交量: ${formatted}`;
      },
    },
    series: [
      {
        name: '成交量',
        type: 'bar' as const,
        data: volumes.map((v) => ({
          value: v,
          itemStyle: { color: v > avg20 ? '#cf1322' : '#3f8600' },
        })),
        barMaxWidth: 24,
      },
    ],
  };
}

/* ---------- Component ---------- */

const VolumePanel: React.FC = () => {
  const { selectedSymbol, selectedMarket, analysisDays } = useStockStore();

  const { data, isLoading, isError } = useQuery<VolumeResponse>({
    queryKey: ['volume', selectedSymbol, selectedMarket, analysisDays],
    queryFn: () => getVolume(selectedSymbol, selectedMarket, analysisDays),
    enabled: !!selectedSymbol,
    staleTime: 5 * 60 * 1000,
  });

  const volumeStatus = useMemo(() => getVolumeStatus(data?.data ?? []), [data?.data]);
  const priceDirection = useMemo(() => getPriceDirection(data?.data), [data?.data]);

  const latestVolumeRatio = useMemo(() => {
    if (!data?.data || data.data.length === 0) return undefined;
    return (data.data[data.data.length - 1] as any)?.volume_ratio;
  }, [data?.data]);

  const interpretation = useMemo(
    () => buildInterpretation(volumeStatus, priceDirection, latestVolumeRatio),
    [volumeStatus, priceDirection, latestVolumeRatio],
  );

  const chartOption = useMemo(() => getVolumeChartOption(data?.data ?? []), [data?.data]);

  const avg5d = useMemo(() => {
    if (!data?.data || data.data.length === 0) return 0;
    const recent5 = data.data.slice(-5);
    return computeAvg(recent5.map((d: any) => d.volume ?? 0));
  }, [data?.data]);

  const avg20d = useMemo(() => {
    if (!data?.data || data.data.length === 0) return 0;
    const recent20 = data.data.slice(-20);
    return computeAvg(recent20.map((d: any) => d.volume ?? 0));
  }, [data?.data]);

  if (!selectedSymbol) {
    return (
      <Card title="量能分析" size="small">
        <Empty description="请先选择股票" />
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card title="量能分析" size="small">
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card title="量能分析" size="small">
        <Empty description="数据加载失败" />
      </Card>
    );
  }

  if (data.data.length === 0) {
    return (
      <Card title="量能分析" size="small">
        <Empty description="暂无量能数据" />
      </Card>
    );
  }

  return (
    <Card title="量能分析" size="small" styles={{ body: { padding: '12px 16px' } }}>
      {/* ---- Status badges ---- */}
      <Row gutter={8} align="middle" style={{ marginBottom: 12 }}>
        <Col>
          <Tag
            color={volumeStatus.color}
            icon={volumeStatus.icon}
            style={{ fontSize: 13 }}
          >
            {volumeStatus.label}
          </Tag>
        </Col>
        <Col>
          <Tag color={priceDirection.color} style={{ fontSize: 13 }}>
            {priceDirection.label}
          </Tag>
        </Col>
        {latestVolumeRatio !== undefined && (
          <Col>
            <Text type="secondary" style={{ fontSize: 12 }}>
              量比: <Text strong>{latestVolumeRatio.toFixed(2)}</Text>
            </Text>
          </Col>
        )}
      </Row>

      {/* ---- Interpretation ---- */}
      <div
        style={{
          background: '#fafafa',
          borderRadius: 4,
          padding: '8px 12px',
          marginBottom: 12,
          fontSize: 13,
          color: '#595959',
          lineHeight: 1.6,
        }}
      >
        {interpretation}
      </div>

      {/* ---- Mini bar chart ---- */}
      <ReactECharts option={chartOption} style={{ height: 150 }} opts={{ renderer: 'svg' }} />

      {/* ---- Avg volume stats ---- */}
      <Row gutter={16} style={{ marginTop: 12 }}>
        <Col span={12}>
          <Statistic
            title="5日均量"
            value={avg5d}
            formatter={() => formatNumber(avg5d)}
            valueStyle={{ fontSize: 14 }}
          />
        </Col>
        <Col span={12}>
          <Statistic
            title="20日均量"
            value={avg20d}
            formatter={() => formatNumber(avg20d)}
            valueStyle={{ fontSize: 14 }}
          />
        </Col>
      </Row>
    </Card>
  );
};

export default VolumePanel;
