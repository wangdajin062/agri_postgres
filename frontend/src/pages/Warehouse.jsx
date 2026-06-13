import React, { useEffect, useState } from 'react'
import { Row, Col, Card, Table, Tag, Button, Form, Input, InputNumber, Select, message, Statistic, Tooltip } from 'antd'
import { WarningOutlined, PlusOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import api from '../api/client'
import dayjs from 'dayjs'

const ZONES = ['A', 'B', 'C', 'D']
const TEMP_ZONES = ['常温', '冷藏', '冷冻']

export default function Warehouse() {
  const [items, setItems] = useState([])
  const [heatmap, setHeatmap] = useState([])
  const [expiryAlerts, setExpiryAlerts] = useState([])
  const [kpis, setKpis] = useState({})
  const [form] = Form.useForm()
  const [adding, setAdding] = useState(false)
  const [showForm, setShowForm] = useState(false)

  const fetchAll = () => {
    api.get('/warehouse/items').then(r => setItems(r.data))
    api.get('/warehouse/heatmap').then(r => setHeatmap(r.data))
    api.get('/warehouse/expiry-alerts?days_threshold=15').then(r => setExpiryAlerts(r.data))
    api.get('/warehouse/kpis').then(r => setKpis(r.data))
  }

  useEffect(() => { fetchAll() }, [])

  const onAdd = async (values) => {
    setAdding(true)
    try {
      const params = new URLSearchParams(
        Object.entries(values).map(([k, v]) => [k, String(v)])
      ).toString()
      await api.post(`/warehouse/items?${params}`)
      message.success('入库成功')
      form.resetFields()
      setShowForm(false)
      fetchAll()
    } catch (e) {
      message.error('入库失败: ' + (e.response?.data?.detail || e.message))
    } finally {
      setAdding(false)
    }
  }

  const shipItem = async (id) => {
    await api.patch(`/warehouse/items/${id}/ship`)
    setItems(i => i.filter(x => x.id !== id))
    message.success('出库成功')
    fetchAll()
  }

  // Heatmap chart
  const zones = [...new Set(heatmap.map(h => h.zone))].sort()
  const racks = [...new Set(heatmap.map(h => h.rack))].sort()
  const heatData = heatmap.map(h => [zones.indexOf(h.zone), racks.indexOf(h.rack), h.item_count])

  const heatmapOption = {
    tooltip: { formatter: p => `区${p.data[0]} 货架${p.data[1]}: ${p.data[2]}批` },
    xAxis: { type: 'category', data: zones, name: '区域' },
    yAxis: { type: 'category', data: racks, name: '货架' },
    visualMap: { min: 0, max: 10, calculable: true, orient: 'horizontal', left: 'center', bottom: 0, inRange: { color: ['#f0f9e8', '#52c41a', '#1a4a2e'] } },
    series: [{ type: 'heatmap', data: heatData, label: { show: true } }],
    grid: { left: 60, right: 20, top: 20, bottom: 60 },
  }

  const columns = [
    { title: '批次ID', dataIndex: 'batch_id', ellipsis: true, width: 140 },
    { title: '产品', dataIndex: 'product_name', width: 100 },
    { title: '库位', render: (_, r) => `${r.location_zone}-${r.location_rack}`, width: 80 },
    { title: '数量(kg)', dataIndex: 'quantity_kg', render: v => v?.toFixed(0), width: 90 },
    {
      title: '到期日', dataIndex: 'expiry_date', width: 110,
      render: v => {
        if (!v) return '--'
        const days = dayjs(v).diff(dayjs(), 'day')
        return <Tag color={days < 7 ? 'red' : days < 15 ? 'orange' : 'green'}>{dayjs(v).format('MM-DD')} ({days}天)</Tag>
      }
    },
    { title: '状态', dataIndex: 'status', render: s => <Tag color="blue">{s}</Tag>, width: 80 },
    {
      title: '操作', key: 'act', width: 80,
      render: (_, row) => <Button size="small" danger onClick={() => shipItem(row.id)}>出库</Button>
    },
  ]

  const expiryColumns = [
    { title: '产品', dataIndex: 'product_name' },
    { title: '库位', render: (_, r) => `${r.location_zone}-${r.location_rack}` },
    { title: '数量(kg)', dataIndex: 'quantity_kg', render: v => v?.toFixed(0) },
    { title: '剩余天数', dataIndex: 'days_remaining', render: d => <Tag color={d < 7 ? 'red' : 'orange'}>{d}天</Tag> },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        {[
          { title: '在库批次', value: kpis.in_stock, suffix: '批', color: '#52c41a' },
          { title: '已出库', value: kpis.shipped, suffix: '批', color: '#1890ff' },
          { title: '总重量(kg)', value: kpis.total_kg?.toFixed(0), color: '#722ed1' },
          { title: '过期批次', value: kpis.expired, suffix: '批', color: '#f5222d' },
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
          <Card title="仓储热力图 (库存密度)" bordered={false} style={{ borderRadius: 10 }}>
            <ReactECharts option={heatmapOption} style={{ height: 280 }} />
          </Card>
        </Col>
        <Col xs={24} md={10}>
          <Card
            title={<span><WarningOutlined style={{ color: '#fa8c16' }} /> 近效期预警 (≤15天)</span>}
            bordered={false}
            style={{ borderRadius: 10 }}
          >
            <Table dataSource={expiryAlerts} columns={expiryColumns} rowKey="id" size="small" pagination={{ pageSize: 5 }} />
          </Card>
        </Col>
      </Row>

      <Row style={{ marginTop: 16 }}>
        <Col span={24}>
          <Card
            title="库存明细"
            bordered={false}
            style={{ borderRadius: 10 }}
            extra={
              <Button type="primary" icon={<PlusOutlined />} onClick={() => setShowForm(v => !v)}>
                {showForm ? '收起' : 'RFID入库'}
              </Button>
            }
          >
            {showForm && (
              <Form form={form} layout="inline" onFinish={onAdd} style={{ marginBottom: 16, flexWrap: 'wrap', gap: 8 }}
                initialValues={{ shelf_life_days: 30, temperature_zone: '冷藏', location_zone: 'A', location_rack: 'R01' }}>
                <Form.Item name="batch_id" rules={[{ required: true }]}><Input placeholder="批次ID" /></Form.Item>
                <Form.Item name="product_name" rules={[{ required: true }]}><Input placeholder="产品名称" /></Form.Item>
                <Form.Item name="quantity_kg" rules={[{ required: true }]}><InputNumber placeholder="重量(kg)" min={1} /></Form.Item>
                <Form.Item name="location_zone"><Select options={ZONES.map(z => ({ value: z, label: `${z}区` }))} style={{ width: 80 }} /></Form.Item>
                <Form.Item name="location_rack"><Input placeholder="货架号" style={{ width: 80 }} /></Form.Item>
                <Form.Item name="rfid_tag" rules={[{ required: true }]}><Input placeholder="RFID标签" /></Form.Item>
                <Form.Item name="shelf_life_days"><InputNumber placeholder="保质期(天)" min={1} addonAfter="天" /></Form.Item>