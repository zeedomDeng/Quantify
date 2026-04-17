import React, { useState } from 'react';
import { Radio, Typography, Space } from 'antd';
import MarketHeatmap from '../components/charts/MarketHeatmap';

const { Title } = Typography;

const MarketOverview: React.FC = () => {
  const [market, setMarket] = useState<string>('a');
  const [boardType, setBoardType] = useState<string>('industry');

  return (
    <div style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
      <div
        style={{
          marginBottom: 16,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          flexShrink: 0,
        }}
      >
        <Space>
          <Title level={4} style={{ margin: 0 }}>
            市场总览
          </Title>
        </Space>
        <Space size="middle">
          <Radio.Group
            value={market}
            onChange={(e) => setMarket(e.target.value)}
            optionType="button"
            buttonStyle="solid"
            size="small"
          >
            <Radio.Button value="a">A股</Radio.Button>
            <Radio.Button value="hk">港股</Radio.Button>
          </Radio.Group>
          <Radio.Group
            value={boardType}
            onChange={(e) => setBoardType(e.target.value)}
            optionType="button"
            buttonStyle="solid"
            size="small"
          >
            <Radio.Button value="industry">行业</Radio.Button>
            <Radio.Button value="concept">概念</Radio.Button>
          </Radio.Group>
        </Space>
      </div>

      <div style={{ flex: 1, minHeight: 0 }}>
        <MarketHeatmap market={market} boardType={boardType} />
      </div>
    </div>
  );
};

export default MarketOverview;
