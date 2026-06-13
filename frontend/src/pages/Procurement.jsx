import React, { useEffect, useState } from 'react'
import { Row, Col, Card, Form, InputNumber, Select, Button, Table, Tag, Space, message, Descriptions, Divider } from 'antd'
import { ThunderboltOutlined, CheckCircleOutlined } from '@ant-design/icons'
import ReactECharts from 'echarts-for-react'
import api from '../api/client'
import dayjs from 'dayjs'

const CROP_TYPES = ['大豆', '玉米', '小麦', '水稻', '蔬菜', '水果', '棉花']

export default function Procurement() {
  const [form] = Form.useForm()
  const [suppliers, setSuppliers] = useState([])
  const [plans, setPlans] = useState([])
  const [optimizing, setOptimizing] = useState(false)
  const [lastResult, setLastResult] = useState(null)

  useEffect(() => {
    api.get('/procurement/suppliers').then(r => setSuppliers(r.data))
    api.get('/procurement/plans').then(r => setPlans(r.data))
  }, [])

  const onOptimize = async (values) => {
    setOptimizing(true)
    try {
      const { data } = await api.post(
        `/procurement/optimize?crop_type=${values.crop_type}&demand_tons=${values.demand_tons}&period_days=${values.period_days}`
      )
      setLastResult(data)
      setPlans(p => [data, ...p])
      message.success('MILP优化完成！')
    } catch (e) {
      message.error('优化失败: ' + (e.response?.data?.detail || e.message))
    } finally {
      setOptimizing(false)
    }
  }

  const confirmPlan = async (id) => {
    await api.patch(`/procurement/plans/${id}/confirm`)
    setPlans(p => p.map(x => x.id === id ? { ...x, status: 'confirmed' } : x))
    message.success('采购计划已确认')
  }

  const planColumns = [
    { title: '创建时间', dataIndex: 'created_at', render: v => dayjs(v).format('YYYY-MM-DD HH:mm'), width: 150 },
    { title: '品类', dataIndex: 'crop_type', width: 80 },
    { title: '需求量(吨)', dataIndex: 'demand_tons', width: 100 },
    { title: '推荐采购量(吨)', dataIndex: 'recommended_quantity_tons', width: 120 },
    { title: '总成本(元)', dataIndex: 'total_cost', render: v => `¥${v?.toLocaleString()}`, width: 120 },
    { title: '质量评分', dataIndex: 'quality_score', render: v => (v * 100).toFixed(1) + '%', width: 90 },
    {
      title: '状态', dataIndex: 'status', width: 100,
      render: s => <Tag color={s === 'confirmed' ? 'green' : 'blue'}>{s === 'confirmed' ? '已确认' : '待确认'}</Tag>
    },
    {
      title: '操作', key: 'act', width: 100,
      render: (_, row) => row.status !== 'confirmed'
        ? <Button size="small" type="primary" onClick={() => confirmPlan(row.id)}>确认</Button>
        : <CheckCircleOutlined style={{ color: '#52c41a' }} />
    },
  ]

  const supplierRadarOption = {
    legend: { data: suppliers.map(s => s.name) },
    radar: {
      indicator: [
        { name: '质量评分', max: 1 },
        { name: '风险评分(反)', max: 1 },
        { name: '物流成本(反)', max: 100 },
      ]
    },
    series: [{
      type: 'radar',
      data: suppliers.map(s => ({
        value: [1 - s.risk_score, 1 - s.risk_score, 100 - (s.logistics_cost_per_ton || 0)],
        name: s.name,
      })),
    }],
  }

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col xs={24} md={8}>
          <Card title="MILP智能采购优化" bordered={false} style={{ borderRadius: 10 }}>
            <Form form={form} layout="vertical" onFinish={onOptimize} initialValues={{ demand_tons: 100, period_days: 30, crop_type: '大豆' }}>
              <Form.Item name="crop_type" label="农产品品类" rules={[{ required: true }]}>
                <Select options={CROP_TYPES.map(c => ({ value: c, label: c }))} />
              </Form.Item>
              <Form.Item name="demand_tons" label="需求量(吨)" rules={[{ required: true }]}>
                <InputNumber min={1} max={10000} style={{ width: '100%' }} addonAfter="吨" />
              </Form.Item>
              <Form.Item name="period_days" label="采购周期(天)">
                <InputNumber min={7} max={90} style={{ width: '100%' }} addonAfter="天" />
              </Form.Item>
              <Button type="primary" htmlType="submit" block icon={<ThunderboltOutlined />} loading={optimizing}>
                运行MILP优化
              </Button>
            </Form>
          </Card>

          {lastResult && (
            <Card title="优化结果" bordered={false} style={{ borderRadius: 10, marginTop: 16 }}>
              <Descriptions column={1} size="small">
                <Descriptions.Item label="总成本">¥{lastResult.total_cost?.toLocaleString()}</Descriptions.Item>
                <Descriptions.Item label="推荐采购量">{lastResult.recommended_quantity_tons} 吨</Descriptions.Item>
                <Descriptions.Item label="质量评分">{(lastResult.quality_score * 100).toFixed(1)}%</Descriptions.Item>
                <Descriptions.Item label="物流成本">¥{lastResult.logistics_cost?.toLocaleString()}</Descriptions.Item>
              </Descriptions>
              {lastResult.milp_result?.allocation && (
                <>
                  <Divider style={{ margin: '8px 0' }} />
                  <p style={{ fontSize: 12, color: '#666', marginBottom: 4 }}>供应商分配方案:</p>
                  {Object.entries(lastResult.milp_result.allocation)
                    .filter(([, qty]) => qty > 0)
                    .map(([sid, qty]) => {
                      const s = suppliers.find(x => x.id === sid)
                      return <Tag key={sid} color="blue" style={{ marginBottom: 4 }}>{s?.name || sid}: {qty}吨</Tag>
                    })}
                </>
              )}
            </Card>
          )}
        </Col>

        <Col xs={24} md={16}>
          <Card title="供应商综合评估雷达图" bordered={false} style={{ borderRadius: 10 }}>
            <ReactECharts option={supplierRadarOption} style={{ height: 280 }} />
          </Card>
        </Col>
      </Row>

      <Row style={{ marginTop: 16 }}>
        <Col span={24}>
          <Card title="采购计划列表" bordered={false} style={{ borderRadius: 10 }}>
            <Table
              dataSource={plans}
              columns={planColumns}
              rowKey="id"
              size="small"
              pagination={{ pageSize: 10 }}
              scroll={{ x: 800 }}
            />
          </Card>
        </Col>
      </Row>
    </div>
  )
}