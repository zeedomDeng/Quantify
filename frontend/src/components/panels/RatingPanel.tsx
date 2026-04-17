import React from 'react';
import { Card, Progress, Statistic, Tag, Typography, Row, Col, Divider, Spin, Empty } from 'antd';
import { ArrowUpOutlined, ArrowDownOutlined } from '@ant-design/icons';
import { useQuery } from '@tanstack/react-query';
import { getRating } from '../../api/analysis';
import useStockStore from '../../store/stockStore';
import type { RatingResponse, RatingPillar } from '../../types/stock';

const { Text } = Typography;

/* ---------- helpers ---------- */

const GRADE_COLORS: Record<string, string> = {
  A: '#faad14',  // gold
  B: '#1890ff',  // blue
  C: '#8c8c8c',  // gray
  D: '#fa8c16',  // orange
  F: '#cf1322',  // red
};

const RATING_LABELS: Record<string, string> = {
  A: '强烈推荐',
  B: '推荐',
  C: '中性',
  D: '谨慎',
  F: '回避',
};

const PILLAR_LABELS: Record<string, string> = {
  profitability: '盈利能力',
  growth: '成长性',
  financial_health: '财务健康',
  valuation: '估值',
  market_sentiment: '市场情绪',
};

/** Compute the position percentage of current price within [low, high] target range. Clamped 0-100. */
function pricePositionPercent(current: number, low: number, high: number): number {
  if (high <= low) return 50;
  const pct = ((current - low) / (high - low)) * 100;
  return Math.max(0, Math.min(100, pct));
}

/* ---------- sub-components ---------- */

/** Visual bar showing current price relative to the target range. */
const PriceRangeBar: React.FC<{
  current: number;
  low: number;
  mid: number;
  high: number;
}> = ({ current, low, mid, high }) => {
  const posPercent = pricePositionPercent(current, low, high);

  return (
    <div style={{ position: 'relative', margin: '16px 0 8px' }}>
      {/* Track */}
      <div
        style={{
          height: 8,
          borderRadius: 4,
          background: 'linear-gradient(to right, #3f8600, #faad14, #cf1322)',
        }}
      />

      {/* Current price marker */}
      <div
        style={{
          position: 'absolute',
          top: -4,
          left: `${posPercent}%`,
          transform: 'translateX(-50%)',
          width: 16,
          height: 16,
          borderRadius: '50%',
          backgroundColor: '#fff',
          border: '3px solid #1890ff',
          boxShadow: '0 1px 4px rgba(0,0,0,0.15)',
        }}
      />

      {/* Labels */}
      <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 6, fontSize: 11 }}>
        <Text type="secondary">{low.toFixed(2)}</Text>
        <Text strong style={{ color: '#faad14' }}>{mid.toFixed(2)}</Text>
        <Text type="secondary">{high.toFixed(2)}</Text>
      </div>
    </div>
  );
};

/** A single breakdown pillar row. */
const PillarRow: React.FC<{ label: string; pillar: RatingPillar }> = ({ label, pillar }) => (
  <div
    style={{
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'space-between',
      padding: '5px 0',
      borderBottom: '1px solid #f5f5f5',
    }}
  >
    <Text style={{ flex: 1 }}>{label}</Text>
    <Tag
      color={
        pillar.score >= 80
          ? 'gold'
          : pillar.score >= 60
            ? 'blue'
            : pillar.score >= 40
              ? 'default'
              : pillar.score >= 20
                ? 'orange'
                : 'red'
      }
      style={{ minWidth: 48, textAlign: 'center' }}
    >
      {pillar.score}
    </Tag>
    <Text type="secondary" style={{ minWidth: 120, textAlign: 'right', fontSize: 11 }}>
      {pillar.details}
    </Text>
  </div>
);

/* ---------- main component ---------- */

const RatingPanel: React.FC = () => {
  const { selectedSymbol, selectedMarket } = useStockStore();

  const { data, isLoading, isError } = useQuery<RatingResponse>({
    queryKey: ['rating', selectedSymbol, selectedMarket],
    queryFn: () => getRating(selectedSymbol, selectedMarket),
    enabled: !!selectedSymbol,
    staleTime: 5 * 60 * 1000,
  });

  /* --- empty / loading / error states --- */

  if (!selectedSymbol) {
    return (
      <Card title="评级与目标价" size="small">
        <Empty description="请先选择股票" />
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card title="评级与目标价" size="small">
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card title="评级与目标价" size="small">
        <Empty description="数据加载失败" />
      </Card>
    );
  }

  /* --- derived values --- */

  const grade = data.rating;
  const gradeColor = GRADE_COLORS[grade] ?? '#8c8c8c';
  const gradeLabel = RATING_LABELS[grade] ?? '中性';
  const dashboardScore = data.score;

  const currentPrice = data.current_price ?? 0;
  const targetLow = data.target_price?.low ?? currentPrice * 0.9;
  const targetMid = data.target_price?.mid ?? currentPrice;
  const targetHigh = data.target_price?.high ?? currentPrice * 1.1;
  const upsidePercent = data.upside_pct ?? (currentPrice > 0 ? ((targetMid - currentPrice) / currentPrice) * 100 : 0);
  const upsidePositive = upsidePercent >= 0;

  const breakdownEntries = data.breakdown
    ? (Object.entries(data.breakdown) as [string, RatingPillar][])
    : [];

  return (
    <Card title="评级与目标价" size="small" styles={{ body: { padding: '16px' } }}>
      {/* ---- Grade + Dashboard Score ---- */}
      <Row gutter={16} align="middle" justify="center" style={{ marginBottom: 8 }}>
        <Col>
          <div style={{ textAlign: 'center' }}>
            <div
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: 64,
                height: 64,
                borderRadius: 12,
                backgroundColor: gradeColor,
                color: '#fff',
                fontSize: 36,
                fontWeight: 800,
                lineHeight: 1,
              }}
            >
              {grade}
            </div>
            <div style={{ marginTop: 4 }}>
              <Tag color={gradeColor} style={{ fontWeight: 600, fontSize: 13 }}>
                {gradeLabel}
              </Tag>
            </div>
          </div>
        </Col>
        <Col>
          <Progress
            type="dashboard"
            percent={dashboardScore}
            size={90}
            strokeColor={gradeColor}
            format={() => (
              <div style={{ lineHeight: 1.2 }}>
                <div style={{ fontSize: 22, fontWeight: 700, color: gradeColor }}>{dashboardScore}</div>
                <div style={{ fontSize: 10, color: '#8c8c8c' }}>综合评分</div>
              </div>
            )}
          />
        </Col>
      </Row>

      {/* ---- Target Price Section ---- */}
      <Divider orientation="left" orientationMargin={0} style={{ margin: '8px 0' }}>
        目标价
      </Divider>

      <Row gutter={16} align="middle">
        <Col span={8}>
          <Statistic
            title="当前价"
            value={currentPrice}
            precision={2}
            valueStyle={{ fontSize: 16, fontWeight: 600 }}
          />
        </Col>
        <Col span={8}>
          <Statistic
            title="目标均价"
            value={targetMid}
            precision={2}
            valueStyle={{ fontSize: 16, fontWeight: 600, color: '#1890ff' }}
          />
        </Col>
        <Col span={8}>
          <Statistic
            title="上涨空间"
            value={Math.abs(upsidePercent)}
            precision={2}
            suffix="%"
            prefix={upsidePositive ? <ArrowUpOutlined /> : <ArrowDownOutlined />}
            valueStyle={{
              fontSize: 16,
              fontWeight: 600,
              color: upsidePositive ? '#cf1322' : '#3f8600',
            }}
          />
        </Col>
      </Row>

      {/* Price range bar */}
      {currentPrice > 0 && (
        <>
          <div style={{ marginTop: 8, fontSize: 12, color: '#8c8c8c' }}>
            目标价格区间
          </div>
          <PriceRangeBar
            current={currentPrice}
            low={targetLow}
            mid={targetMid}
            high={targetHigh}
          />
        </>
      )}

      {/* ---- Breakdown by Pillar ---- */}
      {breakdownEntries.length > 0 && (
        <>
          <Divider orientation="left" orientationMargin={0} style={{ margin: '12px 0 8px' }}>
            评级明细
          </Divider>

          {/* Header */}
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              padding: '4px 0',
              borderBottom: '2px solid #f0f0f0',
              fontSize: 12,
              color: '#8c8c8c',
            }}
          >
            <span style={{ flex: 1 }}>维度</span>
            <span style={{ minWidth: 48, textAlign: 'center' }}>评分</span>
            <span style={{ minWidth: 120, textAlign: 'right' }}>说明</span>
          </div>

          <div style={{ maxHeight: 180, overflowY: 'auto' }}>
            {breakdownEntries.map(([key, pillar]) => (
              <PillarRow
                key={key}
                label={PILLAR_LABELS[key] ?? key}
                pillar={pillar}
              />
            ))}
          </div>
        </>
      )}
    </Card>
  );
};

export default RatingPanel;
