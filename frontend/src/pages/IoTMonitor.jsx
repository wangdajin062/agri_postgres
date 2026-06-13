import React, { useEffect, useState } from 'react'
import { Row, Col, Card, Select, Table, Tag, Spin, Statistic, Button, Space } from 'antd'
import { ReloadOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import api from '../api/client'
import dayjs from 'dayjs'

const SENSOR_FIELDS = [
  { key: 'soil_moisture', label: '土壤墒情(%)', color: '#5470c6' },
  { key: 'soil_ph', label: '土壤pH', color: '#91cc75' },
  { key: 'air_temperature', label: '气温(°C)', color: '#fac858' },
  { key: 'air_humidity', label: '湿度(%)', color: '#ee6666' },
  { key: 'ndvi_index', label: 'NDVI指数', color: '#73c0de' },
  { key: 'co2_concentration', label: 'CO₂(ppm)', color: '#3ba272' },
]

export default function IoTMonitor() {
  const [farms, setFarms] = useState([])
  const [plots, setPlots] = useState([])
  const [selectedPlot, setSelectedPlot] = useState(null)
  const [readings, setReadings] = useState([])
  const [alerts, setAlerts] = useState([])
  const [latest, setLatest] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    api.get('/iot/farms').then(r => setFarms(r.data))
    api.get('/iot/readings/latest').then(r => setLatest(r.data))
    api.get('/iot/alerts?resolved=false&limit=20').then(r => setAlerts(r.data))
    api.get('/iot/plots').then(r => {
      setPlots(r.data)
      if (r.data.length > 0) setSelectedPlot(r.data[0].id)
    })
  }, [])

  useEffect(() => {
    if (!selectedPlot) return
    setLoading(true)
    api.get(`/iot/readings?plot_id=${selectedPlot}&hours=24`)
      .then(r => setReadings(r.data))
      .finally(() => setLoading(false))
  }, [selectedPlot])

  const makeLineOption = (field, label, color) => ({
    tooltip: { trigger: 'axis' },
    xAxis: { type: 'time', axisLabel: { formatter: v => dayjs(v).format('HH:mm') } },
    yAxis: { type: 'value', name: label },
    series: [{
      name: label,
      type: 'line',
      smooth: true,
      data: readings.map(r => [r.timestamp, r[field]?.toFixed(2)]),
      lineStyle: { color },
      itemStyle: { color },
      areaStyle: { color, opacity: 0.1 },
    }],
    grid: { left: 50, right: 20, top: 20, bottom: 40 },
  })

  const alertColumns = [
    { title: '时间', dataIndex: 'created_at', key: 'ts', render: v => dayjs(v).format('MM-DD HH:mm'), width: 120 },
    { title: '等级', dataIndex: 'level', key: 'level', render: l => <Tag color={l === 'critical' ? 'red' : 'orange'}>{l === 'critical' ? '严重' : '警告'}</Tag>, width: 80 },
    { title: '内容', dataIndex: 'message', key: 'msg' },
    {
      title: '操作', key: 'act', width: 80,
      render: (_, row) => (
        <Button size="small" onClick={() => {
          api.patch(`/iot/alerts/${row.id}/resolve`).then(() => {
            setAlerts(a => a.filter(x => x.id !== row.id))
          })
        }}>解除</Button>
      )
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col span={24}>
          <Card
            title="田块选择"
            extra={
              <Space>
                <Select
                  style={{ width: 240 }}
                  placeholder="选择田块"
                  value={selectedPlot}
                  onChange={setSelectedPlot}
                  options={plots.map(p => ({ value: p.id, label: `${p.plot_code} — ${p.crop_type}` }))}
                />
                <Button icon={<ReloadOutlined />} onClick={() => setSelectedPlot(v => v)}>刷新</Button>
              </Space>
            }
            bordered={false}
          >
            <Row gutter={16}>
              {SENSOR_FIELDS.map(f => {
                const latestVal = latest.find(l => l.plot_id === selectedPlot)?.[f.key]
                return (
                  <Col key={f.key} xs={12} md={4}>
                    <Statistic
                      title={f.label}
                      value={latestVal != null ? parseFloat(latestVal.toFixed(2)) : '--'}
                      valueStyle={{ color: f.color, fontSize: 18 }}
                    />
                  </Col>
                )
              })}
            </Row>
          </Card>
        </Col>
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        {SENSOR_FIELDS.map(f => (
          <Col key={f.key} xs={24} md={12} xl={8}>
            <Card title={f.label} size="small" bordered={false} style={{ borderRadius: 10 }}>
              {loading
                ? <div style={{ height: 120, display: 'flex', alignItems: 'center', justifyContent: 'center' }}><Spin /></div>
                : <ReactECharts option={makeLineOption(f.key, f.label, f.color)} style={{ height: 150 }} />
              }
            </Card>
          </Col>
        ))}
      </Row>

      <Row style={{ marginTop: 16 }}>
        <Col span={24}>
          <Card title={`告警列表 (${alerts.length})`} bordered={false} style={{ borderRadius: 10 }}>
            <Table
              dataSource={alerts}
              columns={alertColumns}
              rowKey="id"
              size="small"
              pagination={{ pageSize: 10 }}
              rowClassName={r => r.level === 'critical' ? 'ant-table-row-error' : ''}
            />
          </Card>
        </Col>
      </Row>
    </div>
  )
}