import React, { useState } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { Layout, Menu, Typography, Avatar, Space, Button, Badge } from 'antd'
import {
  DashboardOutlined, CloudOutlined, ShoppingCartOutlined,
  SafetyCertificateOutlined, InboxOutlined, CarOutlined, LogoutOutlined,
} from '@ant-design/icons'
import { useNavigate, useLocation } from 'react-router-dom'

import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import IoTMonitor from './pages/IoTMonitor'
import Procurement from './pages/Procurement'
import Traceability from './pages/Traceability'
import Warehouse from './pages/Warehouse'
import ColdChain from './pages/ColdChain'

const { Header, Sider, Content } = Layout

const NAV_ITEMS = [
  { key: '/', icon: <DashboardOutlined />, label: '数字驾驶舱' },
  { key: '/iot', icon: <CloudOutlined />, label: 'IoT源头监测' },
  { key: '/procurement', icon: <ShoppingCartOutlined />, label: '智能采购计划' },
  { key: '/traceability', icon: <SafetyCertificateOutlined />, label: '区块链溯源' },
  { key: '/warehouse', icon: <InboxOutlined />, label: '仓储数字化' },
  { key: '/coldchain', icon: <CarOutlined />, label: '冷链实时监控' },
]

function AppLayout() {
  const navigate = useNavigate()
  const location = useLocation()
  const [collapsed, setCollapsed] = useState(false)

  const logout = () => {
    localStorage.removeItem('token')
    navigate('/login')
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider collapsible collapsed={collapsed} onCollapse={setCollapsed} theme="dark" width={220}>
        <div style={{ padding: '16px', textAlign: 'center' }}>
          <Typography.Text strong style={{ color: '#52c41a', fontSize: collapsed ? 12 : 14 }}>
            {collapsed ? '农链' : '农产品供应链平台'}
          </Typography.Text>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={NAV_ITEMS}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', boxShadow: '0 1px 4px rgba(0,0,0,0.1)' }}>
          <Typography.Title level={4} style={{ margin: 0 }}>
            {NAV_ITEMS.find(n => n.key === location.pathname)?.label || '农产品供应链数字化平台'}
          </Typography.Title>
          <Space>
            <Avatar style={{ backgroundColor: '#52c41a' }}>管</Avatar>
            <Button icon={<LogoutOutlined />} type="text" onClick={logout}>退出</Button>
          </Space>
        </Header>
        <Content style={{ margin: 16, padding: 16, background: '#f5f5f5', minHeight: 280 }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/iot" element={<IoTMonitor />} />
            <Route path="/procurement" element={<Procurement />} />
            <Route path="/traceability" element={<Traceability />} />
            <Route path="/warehouse" element={<Warehouse />} />
            <Route path="/coldchain" element={<ColdChain />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}

function PrivateRoute({ children }) {
  const token = localStorage.getItem('token')
  return token ? children : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/*" element={<PrivateRoute><AppLayout /></PrivateRoute>} />
      </Routes>
    </BrowserRouter>
  )
}