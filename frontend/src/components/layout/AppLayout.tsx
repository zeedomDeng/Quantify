import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Layout, Menu, Typography } from 'antd';
import {
  LineChartOutlined,
  AppstoreOutlined,
} from '@ant-design/icons';
import StockSearch from '../search/StockSearch';

const { Header, Content } = Layout;
const { Title } = Typography;

interface AppLayoutProps {
  children: React.ReactNode;
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  const navigate = useNavigate();
  const location = useLocation();

  const menuItems = [
    {
      key: '/',
      icon: <LineChartOutlined />,
      label: '个股分析',
    },
    {
      key: '/market',
      icon: <AppstoreOutlined />,
      label: '市场总览',
    },
  ];

  const selectedKey = location.pathname === '/market' ? '/market' : '/';

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header
        style={{
          display: 'flex',
          alignItems: 'center',
          padding: '0 24px',
          background: '#001529',
          gap: 24,
        }}
      >
        <Title
          level={4}
          style={{
            color: '#fff',
            margin: 0,
            whiteSpace: 'nowrap',
            cursor: 'pointer',
          }}
          onClick={() => navigate('/')}
        >
          Quantify
        </Title>

        <div style={{ flex: '0 0 320px' }}>
          <StockSearch />
        </div>

        <Menu
          theme="dark"
          mode="horizontal"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
          style={{ flex: 1, minWidth: 0 }}
        />
      </Header>
      <Content style={{ padding: '16px 24px', background: '#f5f5f5' }}>
        {children}
      </Content>
    </Layout>
  );
};

export default AppLayout;
