import React, { useEffect, useState, useRef } from 'react'
import { Row, Col, Card, Select, Tag, Table, Alert, Statistic, Button, Space, Badge } from 'antd'
import { CarOutlined, ReloadOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import { MapContainer, TileLayer, Marker, Popup, CircleMarker } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import L from 'leaflet'
import api from '../api/client'
import dayjs from 'dayjs'

// Fix leaflet default icon issue in webpack/vite
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
})

const STATUS_COLOR = { moving: '#52c41a', idle: '#faad14', alert: '#f5222d' }
const STATUS_LABEL = { moving: '行驶中', idle: '怠速', alert: '异常' }

export default function ColdChain() {
  const [vehicles, setVehicles] = useState([])
  const [liveMap, setLiveMap] = useState([])
  const [selected, setSelected] = useState(null)
  const [readings, setReadings] = useState([])
  const [stats, setStats] = useState({})
  const [coldAlerts, setColdAlerts] = useState([])
  const timerRef = useRef(null)

  const fetchAll = async () => {
    const [vRes, mRes, sRes, aRes] = await Promise.all([
      api.get('/coldchain/vehicles'),
      api.get('/coldchain/live-map'),
      api.get('/coldchain/stats'),
      api.get('/iot/alerts?resolved=false&limit=10'),
    ])
    setVehicles(vRes.data)
    setLiveMap(mRes.data)
    setStats(sRes.data)
    setColdAlerts(aRes.data.filter(a => a.category === 'coldchain'))
    if (!selected && vRes.data.length > 0) setSelected(vRes.data[0].id)
  }

  useEffect(() => {
    fetchAll()
    timerRef.current = setInterval(fetchAll, 30000)
    return () => clearInterval(timerRef.current)
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!selected) return
    api.get(`/coldchain/vehicles/${selected}/readings?hours=24`).then(r => setReadings(r.data))
  }, [selected])

  const tempOption = {
    tooltip: { trigger: 'axis' },
    legend: { data: ['前厢温度', '后厢温度', '湿度'], top: 0 },
    xAxis: { type: 'time', axisLabel: { formatter: v => dayjs(v).format('HH:mm') } },
    yAxis: [
      { type: 'value', name: '温度(°C)', min: -5, max: 20 },
      { type: 'value', name: '湿度(%)', min: 50, max: 100, splitLine: { show: false } },
    ],
    series: [
      {
        name: '前厢温度', type: 'line', smooth: true, yAxisIndex: 0,
        data: readings.map(r => [r.timestamp, r.temperature_front?.toFixed(1)]),
        markLine: { data: [{ yAxis: 8, name: '上限', lineStyle: { color: '#f5222d' } }, { yAxis: 2, name: '下限', lineStyle: { color: '#1890ff' } }] },
        itemStyle: { color: '#1890ff' }, areaStyle: { color: '#1890ff', opacity: 0.08 },
      },
      {
        name: '后厢温度', type: 'line', smooth: true, yAxisIndex: 0,
        data: readings.map(r => [r.timestamp, r.temperature_rear?.toFixed(1)]),
        itemStyle: { color: '#52c41a' },
      },
      {
        name: '湿度', type: 'line', smooth: true, yAxisIndex: 1,
        data: readings.map(r => [r.timestamp, r.humidity?.toFixed(1)]),
        itemStyle: { color: '#fa8c16' }, lineStyle: { type: 'dashed' },
      },
    ],
    grid: { left: 55, right: 55, top: 40, bottom: 40 },
  }

  const doorShockData = readings.filter(r => r.door_opened || r.shock_detected)

  return (
    <div>
      <Row gutter={[16, 16]}>
        {[
          { title: '在途车辆', value: stats.vehicles_in_transit, suffix: '辆', color: '#52c41a' },
          { title: '车辆总数', value: stats.vehicles_total, suffix: '辆', color: '#1890ff' },
          { title: '24h冷链告警', value: stats.active_alerts_24h, suffix: '条', color: '#f5222d' },
          { title: '近1h均温', value: stats.avg_temperature_1h, suffix: '°C', color: '#722ed1' },
        ].map(k => (
          <Col key={k.title} xs={12} md={6}>
            <Card bordered={false} style={{ borderRadius: 10 }}>
              <Statistic title={k.title} value={k.value ?? '--'} suffix={k.suffix} valueStyle={{ color: k.color, fontWeight: 700 }} />
            </Card>
          </Col>
        ))}
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} md={14}>
          <Card
            title="实时GIS地图 — 车辆位置"
            bordered={false}
            style={{ borderRadius: 10 }}
            extra={<Button icon={<ReloadOutlined />} size="small" onClick={fetchAll}>刷新</Button>}
          >
            <MapContainer center={[39.9, 116.4]} zoom={4} style={{ height: 320, borderRadius: 8 }}>
              <TileLayer
                url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
                attribution='© OpenStreetMap contributors'
              />
              {liveMap.map(v => (
                <CircleMarker
                  key={v.id}
                  center={[v.latitude, v.longitude]}
                  radius={10}
                  color={STATUS_COLOR[v.status] || '#888'}
                  fillOpacity={0.8}
                >
                  <Popup>
                    <b>{v.plate_number}</b><br />
                    状态: {STATUS_LABEL[v.status]}<br />
                    目的地: {v.destination}<br />
                    预计到达: {v.eta ? dayjs(v.eta).format('MM-DD HH:mm') : '--'}
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
            <div style={{ marginTop: 8, display: 'flex', gap: 16 }}>
              {Object.entries(STATUS_LABEL).map(([k, v]) => (
                <span key={k}><Badge color={STATUS_COLOR[k]} text={v} /></span>
              ))}
            </div>
          </Card>
        </Col>

        <Col xs={24} md={10}>
          <Card title="告警事件" bordered={false} style={{ borderRadius: 10, maxHeight: 380, overflowY: 'auto' }}>
            {coldAlerts.length === 0
              ? <Alert message="当前无冷链告警" type="success" showIcon />
              : coldAlerts.map(a => (
                <Alert
                  key={a.id}
                  message={a.message}
                  description={dayjs(a.created_at).format('HH:mm:ss')}