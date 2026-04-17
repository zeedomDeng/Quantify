import { Routes, Route } from 'react-router-dom';
import { ConfigProvider } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import dayjs from 'dayjs';
import 'dayjs/locale/zh-cn';
import AppLayout from './components/layout/AppLayout';
import StockDetail from './pages/StockDetail';
import MarketOverview from './pages/MarketOverview';

dayjs.locale('zh-cn');

function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      theme={{
        token: {
          colorPrimary: '#1677ff',
          borderRadius: 6,
        },
      }}
    >
      <AppLayout>
        <Routes>
          <Route path="/" element={<StockDetail />} />
          <Route path="/market" element={<MarketOverview />} />
        </Routes>
      </AppLayout>
    </ConfigProvider>
  );
}

export default App;
