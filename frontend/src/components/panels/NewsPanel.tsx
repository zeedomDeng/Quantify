import React from 'react';
import { Card, Timeline, Typography, Empty, Spin } from 'antd';
import { useQuery } from '@tanstack/react-query';
import { getStockNews } from '../../api/news';
import useStockStore from '../../store/stockStore';

const { Text, Link } = Typography;

/* sentiment config removed - backend no longer provides sentiment */

const NewsPanel: React.FC = () => {
  const { selectedSymbol, selectedMarket } = useStockStore();

  const { data: newsData, isLoading } = useQuery({
    queryKey: ['stockNews', selectedSymbol, selectedMarket],
    queryFn: () => getStockNews(selectedSymbol, selectedMarket),
    enabled: !!selectedSymbol,
  });

  const newsItems = newsData?.data ?? [];

  const formatTime = (timeStr: string): string => {
    if (!timeStr) return '';
    const date = new Date(timeStr);
    if (isNaN(date.getTime())) return timeStr;
    const now = new Date();
    const diffMs = now.getTime() - date.getTime();
    const diffHours = diffMs / (1000 * 60 * 60);

    if (diffHours < 1) {
      const diffMin = Math.floor(diffMs / (1000 * 60));
      return `${Math.max(1, diffMin)}分钟前`;
    }
    if (diffHours < 24) {
      return `${Math.floor(diffHours)}小时前`;
    }
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    const hour = String(date.getHours()).padStart(2, '0');
    const min = String(date.getMinutes()).padStart(2, '0');
    if (date.getFullYear() === now.getFullYear()) {
      return `${month}-${day} ${hour}:${min}`;
    }
    return `${date.getFullYear()}-${month}-${day} ${hour}:${min}`;
  };

  const renderContent = () => {
    if (!selectedSymbol) {
      return (
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="请先选择股票" />
        </div>
      );
    }

    if (isLoading) {
      return (
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Spin tip="加载新闻..." />
        </div>
      );
    }

    if (newsItems.length === 0) {
      return (
        <div style={{ height: 280, display: 'flex', justifyContent: 'center', alignItems: 'center' }}>
          <Empty description="暂无相关新闻" />
        </div>
      );
    }

    return (
      <div style={{ maxHeight: 400, overflowY: 'auto', paddingRight: 4 }}>
        <Timeline
          items={newsItems.map((item, index) => {
            return {
              key: index,
              color: 'gray',
              children: (
                <div style={{ paddingBottom: 4 }}>
                  <div style={{ marginBottom: 4 }}>
                    {item.url ? (
                      <Link
                        href={item.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        style={{ fontSize: 13, fontWeight: 500 }}
                      >
                        {item.title}
                      </Link>
                    ) : (
                      <Text strong style={{ fontSize: 13 }}>
                        {item.title}
                      </Text>
                    )}
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
                    {item.publish_time && (
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        {formatTime(item.publish_time)}
                      </Text>
                    )}
                    {item.source && (
                      <Text type="secondary" style={{ fontSize: 11 }}>
                        {item.source}
                      </Text>
                    )}
                  </div>
                  {item.content && (
                    <Text
                      type="secondary"
                      style={{ fontSize: 11, marginTop: 4, display: 'block' }}
                      ellipsis={{ tooltip: item.content }}
                    >
                      {item.content}
                    </Text>
                  )}
                </div>
              ),
            };
          })}
        />
      </div>
    );
  };

  return (
    <Card title="相关新闻" size="small">
      {renderContent()}
    </Card>
  );
};

export default NewsPanel;
