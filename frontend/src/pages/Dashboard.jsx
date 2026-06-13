import React, { useEffect, useState, useRef } from 'react'
import { Row, Col, Card, Statistic, Alert, Badge, Typography, Spin } from 'antd'
import {
  ClusterOutlined, WarningOutlined, CarOutlined,
  InboxOutlined, ShoppingCartOutlined, RiseOutlined,
} from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import api from '../api/client'

const KPI_CARD = ({ title, value, suffix, icon, color }) => (
  <Card bordered={false} style={{ borderRadius: 10, boxShadow: '0 2px 8px rgba(0,0,0,0.08)' }}>
    <Statistic
      title={<span style={{ fontSize: 13 }}>{title}</span>}
      value={value ?? '--'}
      suffix={suffix}
      prefix={React.cloneElement(icon, { style: { color, fontSize: 20 } })}
      valueStyle={{ color, fontWeight: 700 }}
    />
  </Card>
)

export default function Dashboard() {
  const [kpis, setKpis] = useState(null)
  const [alerts, setAlerts] = useState([])
  const [loading, setLoading] = useState(true)
  const wsRef = useRef(null)

  const fetchData = async () => {
    try {
      const [kpiRes, alertRes] = await Promise.all([
        api.get('/dashboard/kpis'),
        api.get('/iot/alerts?resolved=false&limit=5'),
      ])
      setKpis(kpiRes.data)
      setAlerts(alertRes.data)
    } catch (e) {
      console.error(e)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchData()
    const timer = setInterval(fetchData, 30000)

    // WebSocket for live updates
    const wsProto = window.location.protocol === 'https:' ? 'wss' : 'ws'
    const ws = new WebSocket(`${wsProto}://${window.location.host}/ws/live`)
    ws.onmessage = () => fetchData()
    wsRef.current = ws

    return () => {
      clearInterval(timer)
      ws.close()
    }
  }, [])

  const gaugeOption = (value, name, max) => ({
    series: [{
      type: 'gauge',
      min: 0, max,
      progress: { show: true, width: 12 },
      axisLine: { lineStyle: { width: 12 } },
      axisTick: { show: false },
      splitLine: { show: false },
      axisLabel: { show: false },
      pointer: { show: true, width: 4 },
      detail: { valueAnimation: true, fontSize: 18, fontWeight: 700, color: '#52c41a', formatter: '{value}' },
      title: { show: true, offsetCenter: [0, '70%'], fontSize: 12, color: '#666' },
      data: [{ value: value ?? 0, name }],
      color: ['#52c41a'],
    }],
  })

  if (loading) return <div style={{ textAlign: 'center', padding: 100 }}><Spin size="large" /></div>

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="合作农场数" value={kpis?.total_farms} icon={<ClusterOutlined />} color="#52c41a" />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="活跃告警" value={kpis?.active_alerts} icon={<WarningOutlined />} color={kpis?.active_alerts > 5 ? '#f5222d' : '#fa8c16'} />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="运输中车辆" value={kpis?.vehicles_in_transit} icon={<CarOutlined />} color="#1890ff" />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="在库货物" value={kpis?.warehouse_items} suffix="批" icon={<InboxOutlined />} color="#722ed1" />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="待确认采购" value={kpis?.pending_procurement_plans} suffix="个" icon={<ShoppingCartOutlined />} color="#eb2f96" />
        </Col>
        <Col xs={24} sm={12} md={8} lg={4}>
          <KPI_CARD title="供应计划完成率" value={kpis?.supply_plan_completion_rate} suffix="%" icon={<RiseOutlined />} color="#52c41a" />
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} md={8}>
          <Card title="平均土壤墒情" bordered={false} style={{ borderRadius: 10 }}>
            <ReactECharts option={gaugeOption(kpis?.avg_soil_moisture, '%', 100)} style={{ height: 180 }} />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card title="平均NDVI指数" bordered={false} style={{ borderRadius: 10 }}>
            <ReactECharts option={gaugeOption(parseFloat((kpis?.avg_ndvi * 100).toFixed(1)), '×100', 100)} style={{ height: 180 }} />
          </Card>
        </Col>
        <Col xs={24} md={8}>
          <Card title="实时告警列表" bordered={false} style={{ borderRadius: 10, maxHeight: 240, overflowY: 'auto' }}>
            {alerts.length === 0 ? (
              <Typography.Text type="secondary">暂无活跃告警</Typography.Text>
            ) : (
              alerts.map(a => (
                <Alert
                  key={a.id}
                  message={a.message}
                  type={a.level === 'critical' ? 'error' : 'warning'}
                  showIcon
                  style={{ marginBottom: 8, fontSize: 12 }}
                  banner
                />
              ))
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}