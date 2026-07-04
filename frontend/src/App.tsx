import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ConfigProvider, theme } from 'antd';
import zhCN from 'antd/locale/zh_CN';
import AppLayout from './components/layout/AppLayout';
import DashboardPage from './pages/DashboardPage';
import DataUploadPage from './pages/DataUploadPage';
import IndicatorPage from './pages/IndicatorPage';
import OrgProfilePage from './pages/OrgProfilePage';
import AgentChatPage from './pages/AgentChatPage';
import ReportPage from './pages/ReportPage';
import ProjectShowcasePage from './pages/ProjectShowcasePage';
import PreprocessingPage from './pages/PreprocessingPage';
import { SessionProvider } from './hooks/useSession';

const queryClient = new QueryClient();

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider
        locale={zhCN}
        theme={{
          token: {
            colorPrimary: '#0e7c86',
            colorInfo: '#0e7c86',
            colorSuccess: '#16a34a',
            colorWarning: '#d97706',
            colorError: '#dc2626',
            borderRadius: 8,
            fontFamily:
              "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'PingFang SC', 'Microsoft YaHei', Roboto, sans-serif",
            colorLink: '#096068',
            colorTextBase: '#1f2a37',
            colorBgLayout: '#f5f7fa',
            controlHeight: 36,
          },
          components: {
            Layout: {
              siderBg: '#ffffff',
              headerBg: '#ffffff',
              bodyBg: '#f5f7fa',
              headerHeight: 56,
              headerPadding: '0 24px',
            },
            Menu: {
              itemBg: 'transparent',
              subMenuItemBg: 'transparent',
              itemSelectedBg: '#e6f4f5',
              itemSelectedColor: '#096068',
              itemHoverBg: '#f1f9fa',
              itemColor: '#4b5563',
              itemBorderRadius: 8,
            },
            Card: {
              borderRadiusLG: 14,
              colorBorderSecondary: '#e7ebf0',
              boxShadowTertiary: '0 1px 2px rgba(15,23,42,0.04)',
            },
            Table: {
              headerBg: '#fafbfc',
              headerColor: '#4b5563',
              borderColor: '#eef2f6',
              rowHoverBg: '#f1f9fa',
              cellPaddingBlock: 12,
            },
            Button: { controlHeight: 36, fontWeight: 500 },
            Statistic: { contentFontSize: 24 },
          },
          algorithm: theme.defaultAlgorithm,
        }}
      >
        <BrowserRouter>
          <SessionProvider>
            <Routes>
              <Route path="/" element={<ProjectShowcasePage />} />
              <Route element={<AppLayout />}>
                <Route path="/dashboard" element={<DashboardPage />} />
                <Route path="/preprocessing" element={<PreprocessingPage />} />
                <Route path="/upload" element={<DataUploadPage />} />
                <Route path="/indicators" element={<IndicatorPage />} />
                <Route path="/orgs/:id" element={<OrgProfilePage />} />
                <Route path="/agent" element={<AgentChatPage />} />
                <Route path="/reports" element={<ReportPage />} />
              </Route>
            </Routes>
          </SessionProvider>
        </BrowserRouter>
      </ConfigProvider>
    </QueryClientProvider>
  );
}