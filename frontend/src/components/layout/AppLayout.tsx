import { Layout } from 'antd';
import { Outlet } from 'react-router-dom';
import SideMenu from './SideMenu';

const { Content, Sider } = Layout;

export default function AppLayout() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider
        collapsible
        breakpoint="lg"
        width={232}
        theme="light"
        style={{
          borderRight: '1px solid #e7ebf0',
          boxShadow: '1px 0 0 rgba(15,23,42,0.02)',
        }}
      >
        <div
          style={{
            height: 56,
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            padding: '0 20px',
            borderBottom: '1px solid #eef2f6',
          }}
        >
          <div
            style={{
              width: 30,
              height: 30,
              borderRadius: 8,
              background: 'linear-gradient(135deg, #0e7c86, #0aa9b5)',
              color: '#fff',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              fontWeight: 700,
              fontSize: 15,
              boxShadow: '0 2px 8px rgba(14,124,134,0.35)',
            }}
          >
            糖
          </div>
          <div style={{ lineHeight: 1.1 }}>
            <div style={{ fontSize: 15, fontWeight: 600, color: '#1f2a37' }}>糖策 Agent</div>
            <div style={{ fontSize: 11, color: '#9ca3af' }}>医保糖尿病考核助手</div>
          </div>
        </div>
        <SideMenu />
      </Sider>
      <Layout>
        <Content
          style={{
            padding: 24,
            overflow: 'auto',
            background: '#f5f7fa',
          }}
        >
          <div style={{ maxWidth: 1680, margin: '0 auto', width: '100%' }}>
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  );
}