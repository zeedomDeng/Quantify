import React, { useState } from 'react';
import { Input, Radio, Space } from 'antd';
import { SearchOutlined } from '@ant-design/icons';
import useStockStore from '../../store/stockStore';

const StockSearch: React.FC = () => {
  const { selectedMarket, setStock } = useStockStore();
  const setMarket = useStockStore((s) => s.setMarket);
  const [value, setValue] = useState('');

  const handleSubmit = () => {
    const code = value.trim();
    if (!code) return;
    setStock(code, selectedMarket, code);
  };

  return (
    <Space>
      <Radio.Group
        value={selectedMarket}
        onChange={(e) => setMarket(e.target.value)}
        size="small"
        buttonStyle="solid"
      >
        <Radio.Button value="a">A股</Radio.Button>
        <Radio.Button value="hk">港股</Radio.Button>
      </Radio.Group>
      <Input
        style={{ width: 200 }}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        onPressEnter={handleSubmit}
        placeholder="输入股票代码，回车确认"
        prefix={<SearchOutlined style={{ color: '#999' }} />}
        allowClear
      />
    </Space>
  );
};

export default StockSearch;
