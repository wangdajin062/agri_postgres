import React, { useEffect, useState } from 'react'
import { Row, Col, Card, Form, Input, Select, Button, Table, Tag, Steps, Image, Modal, Descriptions, message, Space } from 'antd'
import { SafetyOutlined, QrcodeOutlined, CheckCircleOutlined } from '@ant-design/icons'
import api from '../api/client'
import dayjs from 'dayjs'

const EXPORT_MARKETS = ['EU', 'US', 'JP', 'CN']
const CROP_TYPES = ['大豆', '玉米', '蔬菜', '水果', '小麦']

export default function Traceability() {
  const [batches, setBatches] = useState([])
  const [plots, setPlots] = useState([])
  const [creating, setCreating] = useState(false)
  const [form] = Form.useForm()
  const [qrModal, setQrModal] = useState(null)
  const [verifyResult, setVerifyResult] = useState(null)
  const [selectedBatch, setSelectedBatch] = useState(null)

  useEffect(() => {
    api.get('/traceability/batches').then(r => setBatches(r.data))
    api.get('/iot/plots').then(r => setPlots(r.data))
  }, [])

  const onCreate = async (values) => {
    setCreating(true)
    try {
      const { data } = await api.post(
        `/traceability/batch?product_name=${encodeURIComponent(values.product_name)}&plot_id=${values.plot_id}&export_market=${values.export_market}`
      )
      setBatches(b => [data, ...b])
      message.success(`批次 ${data.batch_id} 已创建并上链！`)
      form.resetFields()
    } catch (e) {
      message.error('创建失败: ' + (e.response?.data?.detail || e.message))
    } finally {
      setCreating(false)
    }
  }

  const showQR = async (batchId) => {
    const { data } = await api.get(`/traceability/qr/${batchId}`)
    setQrModal(data)
  }

  const verifyChain = async (batchId) => {
    const { data } = await api.get(`/traceability/verify/${batchId}`)
    setVerifyResult(data)
    setSelectedBatch(batchId)
  }

  const columns = [
    { title: '批次ID', dataIndex: 'batch_id', key: 'bid', width: 200, ellipsis: true },
    { title: '产品', dataIndex: 'product_name', width: 100 },
    { title: '区块高度', dataIndex: 'block_index', width: 90 },
    {
      title: '区块哈希', dataIndex: 'blockchain_hash', ellipsis: true,
      render: v => <code style={{ fontSize: 11 }}>{v?.slice(0, 16)}…</code>
    },
    { title: '创建时间', dataIndex: 'created_at', render: v => dayjs(v).format('MM-DD HH:mm'), width: 120 },
    {
      title: '操作', key: 'act', width: 160,
      render: (_, row) => (
        <Space>
          <Button size="small" icon={<QrcodeOutlined />} onClick={() => showQR(row.batch_id)}>溯源码</Button>
          <Button size="small" icon={<SafetyOutlined />} onClick={() => verifyChain(row.batch_id)}>验证</Button>
        </Space>
      )
    },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        <Col xs={24} md={8}>
          <Card title="创建溯源批次" bordered={false} style={{ borderRadius: 10 }}>
            <Form form={form} layout="vertical" onFinish={onCreate} initialValues={{ export_market: 'EU' }}>
              <Form.Item name="product_name" label="产品名称" rules={[{ required: true }]}>
                <Select options={CROP_TYPES.map(c => ({ value: c, label: c }))} placeholder="选择产品" />
              </Form.Item>
              <Form.Item name="plot_id" label="关联田块" rules={[{ required: true }]}>
                <Select options={plots.map(p => ({ value: p.id, label: `${p.plot_code} — ${p.crop_type}` }))} placeholder="选择田块" />
              </Form.Item>
              <Form.Item name="export_market" label="出口目标市场">
                <Select options={EXPORT_MARKETS.map(m => ({ value: m, label: m }))} />
              </Form.Item>
              <Button type="primary" htmlType="submit" block loading={creating} icon={<SafetyOutlined />}>
                创建批次并上链
              </Button>
            </Form>
          </Card>

          {verifyResult && (
            <Card title={`链上验证 — ${selectedBatch?.slice(0, 16)}…`} bordered={false} style={{ borderRadius: 10, marginTop: 16 }}>
              <Descriptions column={1} size="small">
                <Descriptions.Item label="链完整性">
                  <Tag color={verifyResult.chain_valid ? 'green' : 'red'}>
                    {verifyResult.chain_valid ? '✓ 验证通过' : '✗ 链已篡改'}
                  </Tag>
                </Descriptions.Item>
                <Descriptions.Item label="总区块数">{verifyResult.total_blocks}</Descriptions.Item>
                <Descriptions.Item label="当前高度">{verifyResult.block_index}</Descriptions.Item>
                <Descriptions.Item label="哈希值">
                  <code style={{ fontSize: 10 }}>{verifyResult.hash}</code>
                </Descriptions.Item>
              </Descriptions>
            </Card>
          )}
        </Col>

        <Col xs={24} md={16}>
          <Card title="批次溯源列表" bordered={false} style={{ borderRadius: 10 }}>
            <Table
              dataSource={batches}
              columns={columns}
              rowKey="id"
              size="small"
              pagination={{ pageSize: 10 }}
              expandable={{
                expandedRowRender: (record) => (
                  <div style={{ padding: '8px 16px' }}>
                    <p style={{ fontWeight: 600, marginBottom: 8 }}>事件链:</p>
                    <Steps
                      direction="vertical"
                      size="small"
                      items={(record.events || []).map((e, i) => ({
                        title: e.event,
                        description: `${dayjs(e.ts).format('MM-DD HH:mm')} ${e.operator || e.market || ''}`,
                        status: 'finish',
                        icon: <CheckCircleOutlined style={{ color: '#52c41a' }} />,
                      }))}
                    />
                    <p style={{ marginTop: 8 }}>
                      <b>合规状态:</b>{' '}
                      {Object.entries(record.compliance_status || {}).map(([k, v]) => (
                        <Tag key={k} color={v ? 'green' : 'red'} style={{ marginRight: 4 }}>{k}</Tag>
                      ))}
                    </p>
                  </div>
                )
              }}
            />
          </Card>
        </Col>
      </Row>

      <Modal
        title="溯源二维码"
        open={!!qrModal}
        onCancel={() => setQrModal(null)}
        footer={null}