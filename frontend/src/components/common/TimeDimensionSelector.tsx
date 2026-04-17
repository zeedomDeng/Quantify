import React from 'react';
import { Radio } from 'antd';
import useStockStore from '../../store/stockStore';
import type { PriceTimeDimension } from '../../store/stockStore';

const TimeDimensionSelector: React.FC = () => {
  const { priceTimeDimension, setPriceTimeDimension } = useStockStore();

  return (
    <Radio.Group
      value={priceTimeDimension}
      onChange={(e) =>
        setPriceTimeDimension(e.target.value as PriceTimeDimension)
      }
      optionType="button"
      buttonStyle="solid"
      size="small"
    >
      <Radio.Button value="daily">日</Radio.Button>
      <Radio.Button value="weekly">周</Radio.Button>
      <Radio.Button value="monthly">月</Radio.Button>
    </Radio.Group>
  );
};

export default TimeDimensionSelector;
