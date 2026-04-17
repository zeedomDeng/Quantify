import React from 'react';
import { Card, Tag, Progress, Typography, Space, Row, Col, Spin, Empty, List } from 'antd';
import { ArrowUpOutlined, ArrowDownOutlined, MinusOutlined } from '@ant-design/icons';
import { useQuery } from '@tanstack/react-query';
import { getRecommendation } from '../../api/analysis';
import useStockStore from '../../store/stockStore';
import type { RecommendationResponse, RecommendationFactor } from '../../types/stock';

const { Text, Paragraph } = Typography;

/* ---------- helpers ---------- */

const ACTION_CONFIG: Record<string, { label: string; color: string; bg: string }> = {
  buy:  { label: '买入', color: '#fff', bg: '#cf1322' },
  sell: { label: '卖出', color: '#fff', bg: '#3f8600' },
  hold: { label: '持有', color: '#fff', bg: '#8c8c8c' },
};

const DIRECTION_CONFIG: Record<string, { color: string; tagColor: string; icon: React.ReactNode }> = {
  bullish: { color: '#cf1322', tagColor: 'red',     icon: <ArrowUpOutlined /> },
  bearish: { color: '#3f8600', tagColor: 'green',   icon: <ArrowDownOutlined /> },
  neutral: { color: '#8c8c8c', tagColor: 'default', icon: <MinusOutlined /> },
  positive: { color: '#cf1322', tagColor: 'red',    icon: <ArrowUpOutlined /> },
  negative: { color: '#3f8600', tagColor: 'green',  icon: <ArrowDownOutlined /> },
};

function confidenceStrokeColor(confidence: number): string {
  if (confidence >= 70) return '#cf1322';
  if (confidence >= 40) return '#faad14';
  return '#8c8c8c';
}

/* ---------- sub-components ---------- */

const ActionBadge: React.FC<{ action: string }> = ({ action }) => {
  const cfg = ACTION_CONFIG[action] ?? ACTION_CONFIG.hold;
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: '8px 32px',
        borderRadius: 8,
        backgroundColor: cfg.bg,
        color: cfg.color,
        fontSize: 28,
        fontWeight: 700,
        letterSpacing: 4,
        lineHeight: 1.4,
      }}
    >
      {cfg.label}
    </div>
  );
};

const FactorRow: React.FC<{ factor: RecommendationFactor }> = ({ factor }) => {
  const dir = DIRECTION_CONFIG[factor.direction] ?? DIRECTION_CONFIG.neutral;
  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        padding: '6px 0',
      }}
    >
      <Space size={8} align="center">
        <span style={{ color: dir.color, fontSize: 14 }}>{dir.icon}</span>
        <Text strong style={{ color: dir.color }}>
          {factor.factor}
        </Text>
      </Space>
      <Space size={8} align="center">
        <Text type="secondary" style={{ fontSize: 12, maxWidth: 80 }} ellipsis>
          {factor.score.toFixed(1)}
        </Text>
        <Tag color={dir.tagColor} style={{ margin: 0, minWidth: 40, textAlign: 'center' }}>
          {(factor.weight * 100).toFixed(0)}%
        </Tag>
      </Space>
    </div>
  );
};

/* ---------- main component ---------- */

const RecommendationPanel: React.FC = () => {
  const { selectedSymbol, selectedMarket } = useStockStore();

  const { data, isLoading, isError } = useQuery<RecommendationResponse>({
    queryKey: ['recommendation', selectedSymbol, selectedMarket],
    queryFn: () => getRecommendation(selectedSymbol, selectedMarket),
    enabled: !!selectedSymbol,
    staleTime: 5 * 60 * 1000,
  });

  /* --- empty / loading / error states --- */

  if (!selectedSymbol) {
    return (
      <Card title="操作建议" size="small">
        <Empty description="请先选择股票" />
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card title="操作建议" size="small">
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载中..." />
        </div>
      </Card>
    );
  }

  if (isError || !data) {
    return (
      <Card title="操作建议" size="small">
        <Empty description="数据加载失败" />
      </Card>
    );
  }

  /* --- render --- */

  const confidencePercent = Math.round(data.confidence * 100);

  return (
    <Card title="操作建议" size="small" styles={{ body: { padding: '16px' } }}>
      {/* Action badge + confidence */}
      <Row gutter={16} align="middle" justify="center" style={{ marginBottom: 16 }}>
        <Col>
          <ActionBadge action={data.action} />
        </Col>
        <Col>
          <Progress
            type="circle"
            percent={confidencePercent}
            size={80}
            strokeColor={confidenceStrokeColor(confidencePercent)}
            format={(pct) => (
              <div style={{ lineHeight: 1.2 }}>
                <div style={{ fontSize: 20, fontWeight: 700 }}>{pct}%</div>
                <div style={{ fontSize: 10, color: '#8c8c8c' }}>置信度</div>
              </div>
            )}
          />
        </Col>
      </Row>

      {/* Factors list */}
      {data.reasons.length > 0 && (
        <>
          <Text type="secondary" style={{ fontSize: 12, marginBottom: 4, display: 'block' }}>
            分析因子
          </Text>
          <List
            size="small"
            dataSource={data.reasons}
            renderItem={(factor: RecommendationFactor) => (
              <List.Item style={{ padding: '2px 0', border: 'none' }}>
                <FactorRow factor={factor} />
              </List.Item>
            )}
            style={{
              maxHeight: 200,
              overflowY: 'auto',
              marginBottom: 12,
              borderTop: '1px solid #f0f0f0',
              borderBottom: '1px solid #f0f0f0',
              padding: '4px 0',
            }}
          />
        </>
      )}

      {/* Summary */}
      {data.summary && (
        <Paragraph
          type="secondary"
          style={{ fontSize: 13, marginBottom: 0, lineHeight: 1.6 }}
        >
          {data.summary}
        </Paragraph>
      )}
    </Card>
  );
};

export default RecommendationPanel;
