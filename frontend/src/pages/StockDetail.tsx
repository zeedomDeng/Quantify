import React from 'react';
import { Row, Col, Typography, Space, Card } from 'antd';
import { StockOutlined } from '@ant-design/icons';
import useStockStore from '../store/stockStore';
import TimeDimensionSelector from '../components/common/TimeDimensionSelector';
import PriceRevenueChart from '../components/charts/PriceRevenueChart';
import FinancialBarChart from '../components/charts/FinancialBarChart';
import TechnicalPanel from '../components/panels/TechnicalPanel';
import VolumePanel from '../components/panels/VolumePanel';
import RecommendationPanel from '../components/panels/RecommendationPanel';
import RatingPanel from '../components/panels/RatingPanel';
import NewsPanel from '../components/panels/NewsPanel';

const { Title, Paragraph } = Typography;

const StockDetail: React.FC = () => {
  const { selectedSymbol, stockName } = useStockStore();

  if (!selectedSymbol) {
    return (
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          minHeight: '60vh',
        }}
      >
        <Card style={{ textAlign: 'center', maxWidth: 480 }}>
          <StockOutlined style={{ fontSize: 64, color: '#1677ff', marginBottom: 16 }} />
          <Title level={3}>欢迎使用 Quantify 股票分析平台</Title>
          <Paragraph type="secondary">
            请在顶部搜索栏输入股票代码或名称，开始分析
          </Paragraph>
        </Card>
      </div>
    );
  }

  return (
    <div>
      <div
        style={{
          marginBottom: 16,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Space>
          <Title level={4} style={{ margin: 0 }}>
            {stockName} ({selectedSymbol})
          </Title>
        </Space>
        <TimeDimensionSelector />
      </div>

      <Row gutter={[16, 16]}>
        {/* Price + Revenue Chart */}
        <Col span={16}>
          <PriceRevenueChart />
        </Col>

        {/* Technical Panel */}
        <Col span={8}>
          <TechnicalPanel />
        </Col>

        {/* Volume Panel */}
        <Col span={8}>
          <VolumePanel />
        </Col>

        {/* Recommendation Panel */}
        <Col span={8}>
          <RecommendationPanel />
        </Col>

        {/* Rating Panel */}
        <Col span={8}>
          <RatingPanel />
        </Col>

        {/* News Panel */}
        <Col span={12}>
          <NewsPanel />
        </Col>

        {/* Financial Bar Chart */}
        <Col span={12}>
          <FinancialBarChart />
        </Col>
      </Row>
    </div>
  );
};

export default StockDetail;
