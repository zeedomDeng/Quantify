import React, { useMemo } from 'react';
import {
  Card,
  Descriptions,
  Tag,
  Progress,
  Statistic,
  Divider,
  Row,
  Col,
  Spin,
  Empty,
} from 'antd';
import {
  ArrowUpOutlined,
  ArrowDownOutlined,
  MinusOutlined,
} from '@ant-design/icons';
import ReactECharts from 'echarts-for-react';
import { useQuery } from '@tanstack/react-query';
import { getTechnical } from '../../api/analysis';
import useStockStore from '../../store/stockStore';
import { formatNumber } from '../../utils/formatters';
import type { TechnicalResponse, MACDData, TrendData, InstitutionalData } from '../../types/stock';

/* ---------- helper functions ---------- */

/** Determine MACD trend from latest data points */
function getMACDTrend(macd: MACDData[]): { label: string; color: string } {
  if (!macd || macd.length < 2) return { label: '中性', color: 'default' };
  const latest = macd[macd.length - 1];
  const prev = macd[macd.length - 2];
  if ((latest.macd ?? 0) > 0 && (latest.macd ?? 0) > (prev.macd ?? 0)) return { label: '看涨', color: 'red' };
  if ((latest.macd ?? 0) < 0 && (latest.macd ?? 0) < (prev.macd ?? 0)) return { label: '看跌', color: 'green' };
  return { label: '中性', color: 'default' };
}

/** Detect recent golden/dead cross within last 5 bars */
function detectCrossover(macd: MACDData[]): { type: '金叉' | '死叉'; date: string } | null {
  if (!macd || macd.length < 5) return null;
  const recent = macd.slice(-5);
  for (let i = recent.length - 1; i >= 1; i--) {
    const cur = recent[i];
    const prev = recent[i - 1];
    // Golden cross: DIF crosses above DEA
    if ((prev.dif ?? 0) <= (prev.dea ?? 0) && (cur.dif ?? 0) > (cur.dea ?? 0)) {
      return { type: '金叉', date: cur.date };
    }
    // Dead cross: DIF crosses below DEA
    if ((prev.dif ?? 0) >= (prev.dea ?? 0) && (cur.dif ?? 0) < (cur.dea ?? 0)) {
      return { type: '死叉', date: cur.date };
    }
  }
  return null;
}

/** Determine trend classification from MA data */
function classifyTrend(trend: TrendData[]): {
  classification: string;
  classColor: string;
  alignment: string;
  alignColor: string;
  support: number | null;
  resistance: number | null;
  strength: number;
} {
  const defaults = {
    classification: '震荡',
    classColor: 'default',
    alignment: '混合',
    alignColor: 'default',
    support: null as number | null,
    resistance: null as number | null,
    strength: 50,
  };

  if (!trend || trend.length < 2) return defaults;

  const latest = trend[trend.length - 1];
  const prev = trend[Math.max(0, trend.length - 20)];

  const ma5 = latest.ma5 ?? 0;
  const ma10 = latest.ma10 ?? 0;
  const ma20 = latest.ma20 ?? 0;
  const prevMa20 = prev.ma20 ?? 0;

  // MA alignment
  const bullishAlign = ma5 > ma10 && ma10 > ma20;
  const bearishAlign = ma5 < ma10 && ma10 < ma20;

  let alignment = '混合';
  let alignColor = 'default';
  if (bullishAlign) { alignment = '多头排列'; alignColor = 'red'; }
  else if (bearishAlign) { alignment = '空头排列'; alignColor = 'green'; }

  // Trend classification based on MA direction
  const ma20Rising = ma20 > prevMa20;
  const ma20Falling = ma20 < prevMa20;

  let classification = '震荡';
  let classColor = 'default';
  if (bullishAlign && ma20Rising) { classification = '上升趋势'; classColor = 'red'; }
  else if (bearishAlign && ma20Falling) { classification = '下降趋势'; classColor = 'green'; }

  // Support (min of MA20, MA60 if available) / Resistance
  const support = latest.ma60 ? Math.min(ma20, latest.ma60) : ma20;
  const resistance = ma5 > ma20 ? ma5 : ma10;

  // Trend strength: how strongly aligned + how consistent the direction
  let strength = 50;
  if (bullishAlign) strength += 20;
  if (bearishAlign) strength -= 20;
  if (ma20Rising) strength += 15;
  if (ma20Falling) strength -= 15;
  // Clamp
  strength = Math.max(0, Math.min(100, strength));

  return { classification, classColor, alignment, alignColor, support, resistance, strength };
}

/** Compute institutional flow signals */
function analyzeInstitutional(data: InstitutionalData[] | undefined): {
  net5d: number;
  net20d: number;
  signal: string;
  signalColor: string;
} {
  const defaults = { net5d: 0, net20d: 0, signal: '中性', signalColor: 'default' };
  if (!data || data.length === 0) return defaults;

  const recent5 = data.slice(-5);
  const recent20 = data.slice(-20);

  const net5d = recent5.reduce((sum, d) => sum + (d.main_net_inflow ?? 0), 0);
  const net20d = recent20.reduce((sum, d) => sum + (d.main_net_inflow ?? 0), 0);

  let signal = '中性';
  let signalColor = 'default';
  if (net5d > 0 && net20d > 0) { signal = '机构增持'; signalColor = 'red'; }
  else if (net5d < 0 && net20d < 0) { signal = '机构减持'; signalColor = 'green'; }

  return { net5d, net20d, signal, signalColor };
}

/** Compute composite score from all factors */
function computeCompositeScore(
  macdData: MACDData[],
  trendInfo: ReturnType<typeof classifyTrend>,
  instInfo: ReturnType<typeof analyzeInstitutional>,
): number {
  let score = 50;

  // MACD contribution (up to +/- 15)
  if (macdData.length >= 1) {
    const latest = macdData[macdData.length - 1];
    if ((latest.macd ?? 0) > 0) score += 15;
    else if ((latest.macd ?? 0) < 0) score -= 15;
  }

  // Trend contribution (up to +/- 20)
  if (trendInfo.classification === '上升趋势') score += 20;
  else if (trendInfo.classification === '下降趋势') score -= 20;

  // MA alignment (up to +/- 10)
  if (trendInfo.alignment === '多头排列') score += 10;
  else if (trendInfo.alignment === '空头排列') score -= 10;

  // Institutional flow (up to +/- 10)
  if (instInfo.signal === '机构增持') score += 10;
  else if (instInfo.signal === '机构减持') score -= 10;

  return Math.max(0, Math.min(100, Math.round(score)));
}

/* ---------- MACD mini chart ---------- */

function getMACDChartOption(macd: MACDData[]) {
  const recentData = macd.slice(-30);
  const dates = recentData.map((d) => d.date.slice(5)); // MM-DD
  const histogram = recentData.map((d) => d.macd ?? 0);
  const difLine = recentData.map((d) => d.dif ?? 0);
  const deaLine = recentData.map((d) => d.dea ?? 0);

  return {
    grid: { top: 10, right: 10, bottom: 20, left: 40 },
    xAxis: {
      type: 'category' as const,
      data: dates,
      axisLabel: { fontSize: 10, interval: Math.floor(recentData.length / 5) },
      axisTick: { show: false },
    },
    yAxis: {
      type: 'value' as const,
      axisLabel: { fontSize: 10 },
      splitLine: { lineStyle: { type: 'dashed' as const, opacity: 0.3 } },
    },
    tooltip: {
      trigger: 'axis' as const,
      textStyle: { fontSize: 11 },
    },
    series: [
      {
        name: 'MACD',
        type: 'bar' as const,
        data: histogram.map((v) => ({
          value: v,
          itemStyle: { color: v >= 0 ? '#cf1322' : '#3f8600' },
        })),
        barMaxWidth: 8,
      },
      {
        name: 'DIF',
        type: 'line' as const,
        data: difLine,
        smooth: true,
        lineStyle: { width: 1.5, color: '#1890ff' },
        symbol: 'none',
      },
      {
        name: 'DEA',
        type: 'line' as const,
        data: deaLine,
        smooth: true,
        lineStyle: { width: 1.5, color: '#faad14' },
        symbol: 'none',
      },
    ],
  };
}

/* ---------- Component ---------- */

const TechnicalPanel: React.FC = () => {
  const { selectedSymbol, selectedMarket, analysisDays } = useStockStore();

  const { data, isLoading, isError } = useQuery<TechnicalResponse>({
    queryKey: ['technical', selectedSymbol, selectedMarket, analysisDays],
    queryFn: () => getTechnical(selectedSymbol, selectedMarket, analysisDays),
    enabled: !!selectedSymbol,
    staleTime: 5 * 60 * 1000,
  });

  const macdTrend = useMemo(() => getMACDTrend(data?.macd ?? []), [data?.macd]);
  const crossover = useMemo(() => detectCrossover(data?.macd ?? []), [data?.macd]);
  const trendInfo = useMemo(() => classifyTrend(data?.trend ?? []), [data?.trend]);
  const instInfo = useMemo(() => analyzeInstitutional(data?.fund_flow), [data?.fund_flow]);
  const compositeScore = useMemo(
    () => computeCompositeScore(data?.macd ?? [], trendInfo, instInfo),
    [data?.macd, trendInfo, instInfo],
  );
  const chartOption = useMemo(() => getMACDChartOption(data?.macd ?? []), [data?.macd]);

  const scoreColor = compositeScore > 60 ? '#cf1322' : compositeScore < 40 ? '#3f8600' : '#8c8c8c';

  if (!selectedSymbol) {
    return (
      <Card title="技术指标" size="small">
        <Empty description="请先选择股票" />
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card title="技术指标" size="small">
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card title="技术指标" size="small">
        <Empty description="数据加载失败" />
      </Card>
    );
  }

  return (
    <Card title="技术指标" size="small" styles={{ body: { padding: '12px 16px' } }}>
      {/* ---- MACD Section ---- */}
      <Divider orientation="left" orientationMargin={0} style={{ margin: '0 0 8px' }}>
        MACD
      </Divider>

      {data.macd.length > 0 ? (
        <>
          <ReactECharts option={chartOption} style={{ height: 140 }} opts={{ renderer: 'svg' }} />

          <Row gutter={8} style={{ marginTop: 8 }}>
            <Col>
              <Tag color={macdTrend.color}>{macdTrend.label}</Tag>
            </Col>
            {crossover && (
              <Col>
                <Tag color={crossover.type === '金叉' ? 'red' : 'green'}>
                  {crossover.type} ({crossover.date.slice(5)})
                </Tag>
              </Col>
            )}
          </Row>
        </>
      ) : (
        <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="暂无MACD数据" />
      )}

      {/* ---- Trend Section ---- */}
      <Divider orientation="left" orientationMargin={0} style={{ margin: '16px 0 8px' }}>
        趋势
      </Divider>

      <Descriptions column={2} size="small" colon={false}>
        <Descriptions.Item label="趋势">
          <Tag color={trendInfo.classColor}>{trendInfo.classification}</Tag>
        </Descriptions.Item>
        <Descriptions.Item label="均线排列">
          <Tag color={trendInfo.alignColor}>{trendInfo.alignment}</Tag>
        </Descriptions.Item>
        {trendInfo.support !== null && (
          <Descriptions.Item label="支撑位">
            {trendInfo.support.toFixed(2)}
          </Descriptions.Item>
        )}
        {trendInfo.resistance !== null && (
          <Descriptions.Item label="压力位">
            {trendInfo.resistance.toFixed(2)}
          </Descriptions.Item>
        )}
      </Descriptions>

      <div style={{ marginTop: 4 }}>
        <span style={{ fontSize: 12, color: '#8c8c8c', marginRight: 8 }}>趋势强度</span>
        <Progress
          percent={trendInfo.strength}
          size="small"
          strokeColor={trendInfo.strength > 60 ? '#cf1322' : trendInfo.strength < 40 ? '#3f8600' : '#8c8c8c'}
          style={{ maxWidth: 200 }}
        />
      </div>

      {/* ---- Institutional Section ---- */}
      <Divider orientation="left" orientationMargin={0} style={{ margin: '16px 0 8px' }}>
        机构动向
      </Divider>

      <Row gutter={16}>
        <Col span={8}>
          <Statistic
            title="5日净流入"
            value={instInfo.net5d}
            precision={2}
            formatter={() => formatNumber(instInfo.net5d)}
            valueStyle={{
              fontSize: 14,
              color: instInfo.net5d > 0 ? '#cf1322' : instInfo.net5d < 0 ? '#3f8600' : '#8c8c8c',
            }}
            prefix={
              instInfo.net5d > 0 ? <ArrowUpOutlined /> : instInfo.net5d < 0 ? <ArrowDownOutlined /> : <MinusOutlined />
            }
          />
        </Col>
        <Col span={8}>
          <Statistic
            title="20日净流入"
            value={instInfo.net20d}
            precision={2}
            formatter={() => formatNumber(instInfo.net20d)}
            valueStyle={{
              fontSize: 14,
              color: instInfo.net20d > 0 ? '#cf1322' : instInfo.net20d < 0 ? '#3f8600' : '#8c8c8c',
            }}
            prefix={
              instInfo.net20d > 0 ? <ArrowUpOutlined /> : instInfo.net20d < 0 ? <ArrowDownOutlined /> : <MinusOutlined />
            }
          />
        </Col>
        <Col span={8}>
          <Statistic
            title="信号"
            value={instInfo.signal}
            valueStyle={{
              fontSize: 14,
              color: instInfo.signalColor === 'red' ? '#cf1322' : instInfo.signalColor === 'green' ? '#3f8600' : '#8c8c8c',
            }}
          />
        </Col>
      </Row>

      {/* ---- Composite Score ---- */}
      <Divider orientation="left" orientationMargin={0} style={{ margin: '16px 0 8px' }}>
        综合评分
      </Divider>

      <div style={{ textAlign: 'center' }}>
        <Statistic
          value={compositeScore}
          suffix="/ 100"
          valueStyle={{ fontSize: 32, fontWeight: 700, color: scoreColor }}
        />
      </div>
    </Card>
  );
};

export default TechnicalPanel;
