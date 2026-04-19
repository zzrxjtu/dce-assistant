import { useState } from 'react'
import {
  Form,
  InputNumber,
  Button,
  Card,
  Statistic,
  Progress,
  List,
  Grid,
  Spin,
  Message,
  Tag,
} from '@arco-design/web-react'
import { IconArrowLeft } from '@arco-design/web-react/icon'
import { useNavigate } from 'react-router-dom'
import { energyApi, PUEResult } from '@/api/energy'

const { Row, Col } = Grid
const FormItem = Form.Item

const ratingColorMap: Record<string, string> = {
  green: 'green',
  blue: 'arcoblue',
  orange: 'orange',
  red: 'red',
}

export default function PueCalculator() {
  const navigate = useNavigate()
  const [form] = Form.useForm()
  const [result, setResult] = useState<PUEResult | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleCalculate() {
    const values = await form.validate()
    setLoading(true)
    try {
      const data = await energyApi.calculatePUE({
        name: '我的数据中心',
        ...values,
      })
      setResult(data as PUEResult)
    } catch {
      Message.error('计算失败，请检查输入')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ padding: 24, maxWidth: 900, margin: '0 auto' }}>
      <Button
        type="text"
        icon={<IconArrowLeft />}
        onClick={() => navigate('/tools')}
        style={{ marginBottom: 16 }}
      >
        返回工具箱
      </Button>
      <h2 style={{ margin: '0 0 24px', color: '#111827' }}>⚡ PUE 计算器</h2>

      <Row gutter={24}>
        {/* Input Form */}
        <Col span={result ? 12 : 24}>
          <Card title="输入各环节功耗">
            <Form form={form} layout="vertical" onSubmit={handleCalculate}>
              <FormItem
                label="IT设备负载 (kW)"
                field="it_load"
                rules={[{ required: true, message: '请输入IT设备负载' }]}
              >
                <InputNumber
                  placeholder="例如 1000"
                  min={1}
                  style={{ width: '100%' }}
                />
              </FormItem>
              <FormItem
                label="制冷系统功耗 (kW)"
                field="cooling_power"
                rules={[{ required: true, message: '请输入制冷系统功耗' }]}
              >
                <InputNumber
                  placeholder="例如 400"
                  min={0}
                  style={{ width: '100%' }}
                />
              </FormItem>
              <FormItem
                label="供配电损耗 (kW)"
                field="power_distribution"
                rules={[{ required: true, message: '请输入供配电损耗' }]}
              >
                <InputNumber
                  placeholder="例如 100"
                  min={0}
                  style={{ width: '100%' }}
                />
              </FormItem>
              <FormItem
                label="照明等辅助 (kW)"
                field="auxiliary"
                rules={[{ required: true, message: '请输入辅助功耗' }]}
              >
                <InputNumber
                  placeholder="例如 50"
                  min={0}
                  style={{ width: '100%' }}
                />
              </FormItem>
              <Button
                type="primary"
                htmlType="submit"
                loading={loading}
                long
              >
                {loading ? '计算中...' : '计算 PUE'}
              </Button>
            </Form>
          </Card>
        </Col>

        {/* Results */}
        {result && (
          <Col span={12}>
            <Card title="计算结果">
              <div style={{ textAlign: 'center', marginBottom: 20 }}>
                <Statistic
                  title="PUE 值"
                  value={result.pue}
                  precision={4}
                  style={{ display: 'inline-block' }}
                />
                <Tag
                  color={ratingColorMap[result.rating_color] || 'green'}
                  style={{ marginLeft: 12, fontSize: 14, padding: '2px 10px' }}
                >
                  {result.rating}
                </Tag>
              </div>

              <div style={{ marginBottom: 16 }}>
                <div style={{ color: '#6b7280', marginBottom: 6 }}>
                  DCiE 利用率 — {result.dcie_percent.toFixed(2)}%
                </div>
                <Progress
                  percent={Math.round(result.dcie_percent)}
                  color="#10B981"
                />
              </div>

              <div style={{ marginBottom: 16 }}>
                <div style={{ fontWeight: 600, marginBottom: 8, color: '#111827' }}>
                  能耗拆解
                </div>
                {Object.entries(result.breakdown).map(([key, pct]) => (
                  <div
                    key={key}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      marginBottom: 6,
                      padding: '4px 0',
                      borderBottom: '1px solid #f3f4f6',
                    }}
                  >
                    <span style={{ color: '#374151' }}>{key}</span>
                    <span style={{ color: '#10B981', fontWeight: 600 }}>
                      {typeof pct === 'number' ? pct.toFixed(1) : pct}%
                    </span>
                  </div>
                ))}
              </div>

              <div>
                <div style={{ fontWeight: 600, marginBottom: 8, color: '#111827' }}>
                  行业对标
                </div>
                {Object.entries(result.benchmark).map(([key, val]) => (
                  <div
                    key={key}
                    style={{
                      display: 'flex',
                      justifyContent: 'space-between',
                      marginBottom: 6,
                    }}
                  >
                    <span style={{ color: '#6b7280' }}>{key}</span>
                    <span style={{ fontWeight: 500 }}>
                      {typeof val === 'number' ? val.toFixed(4) : val}
                    </span>
                  </div>
                ))}
              </div>
            </Card>

            {result.suggestions.length > 0 && (
              <Card
                title="优化建议"
                style={{ marginTop: 16 }}
              >
                <List
                  dataSource={result.suggestions}
                  render={(item, i) => (
                    <List.Item key={i}>
                      <span style={{ color: '#065f46', fontSize: 13 }}>
                        💡 {item}
                      </span>
                    </List.Item>
                  )}
                />
              </Card>
            )}
          </Col>
        )}
      </Row>
    </div>
  )
}
