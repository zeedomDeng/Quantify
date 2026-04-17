import React from 'react';
import { Card, Spin } from 'antd';

interface LoadingCardProps {
  title?: string;
  height?: number;
}

const LoadingCard: React.FC<LoadingCardProps> = ({
  title = '加载中',
  height = 300,
}) => {
  return (
    <Card title={title}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height,
        }}
      >
        <Spin size="large" />
      </div>
    </Card>
  );
};

export default LoadingCard;
