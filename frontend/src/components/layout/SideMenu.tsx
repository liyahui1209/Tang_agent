import { Menu } from 'antd';
import {
  DashboardOutlined, UploadOutlined, BarChartOutlined,
  RobotOutlined, FileTextOutlined, ShareAltOutlined,
} from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: '考核驾驶舱' },
  { key: '/upload', icon: <UploadOutlined />, label: '数据导入' },
  { key: '/indicators', icon: <BarChartOutlined />, label: '指标测算' },
  { key: '/agent', icon: <RobotOutlined />, label: 'Agent 对话' },
  { key: '/reports', icon: <FileTextOutlined />, label: '考核报告' },
  { key: '/showcase', icon: <ShareAltOutlined />, label: '项目展示' },
];

export default function SideMenu() {
  const navigate = useNavigate();
  const location = useLocation();
  const selectedKey = location.pathname.startsWith('/orgs/') ? '/indicators' : location.pathname;

  return (
    <Menu
      theme="light"
      mode="inline"
      selectedKeys={[selectedKey]}
      items={menuItems}
      onClick={({ key }) => navigate(key)}
      style={{
        borderInlineEnd: 'none',
        padding: '8px 12px',
        marginTop: 4,
      }}
    />
  );
}