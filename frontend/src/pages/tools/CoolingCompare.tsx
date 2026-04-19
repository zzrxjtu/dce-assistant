import { useState } from 'react'
import {
  Form,
  InputNumber,
  Select,
  Button,
  Card,
  Table,
  Tag,
  Alert,
  Grid,
  Message,
} from '@arco-design/web-react'
import { IconArrowLeft } from '@arco-design/web-react/icon'
import { useNavigate } from 'react-router-dom'
import { energyApi, CoolingCompareResult, CoolingScheme } from '@/api/energy'

const { Row, Col } = Grid
const FormItem = Form.Item

const REGIONS = ['华北', '东北', '华东', '华中', '西北', '华南', '西南']

export default function CoolingCompare() {
  const navigate = useNavigate()
  const [form] = Form.useForm()
  const [result, setResult] = useState<CoolingCompareResult | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleCompare() {
    const values = await form.validate()
    setLoading(true)
    try {
      const data = await energyApi.compareCooling(values)
      setResult(data as CoolingCompareResult)
    } catch {
      Message.error('分析失败')
    } finally {
      setLoading(false)
    }
  }

  const columns = [
    {
      title: '制冷方案',
      dataIndex: 'scheme_name',
      render: (v: string, row: CoolingScheme) => (
        <span>
          {v}
          {row.recommended && (
            <Tag color="green" style={{ marginLeft: 8 }}>
              推荐
            </Tag>
          )}
        </span>
      ),
    },
    {
      title: 'PUE贡献',
      dataIndex: 'pue_contribution',
      render: (v: number) => `+${v.toFixed(2)}`,
    },
    {
      title: '初投资(万元/kW)',
      dataIndex: 'capex_per_kw',
      render: (v: number) => (v / 10000).toFixed(1),
    },
    {
      title: '年运营成本(万)',
      dataIndex: 'opex_annual_cny',
      render: (v: number) => (v / 10000).toFixed(0),
    },
    {
      title: '5年TCO(万)',
      dataIndex: 'tco_5yr',
      render: (v: number) => (v / 10000).toFixed(0),
    },
    {
      title: '适用性评分',
      dataIndex: 'suitability_score',
      render: (v: number) => (
        <span
          style={{
            color: v >= 8 ? '#10B981' : v >= 6 ? '#6366F1' : '#F59E0B',
            fontWeight: 600,
          }}
        >
          {v}/10
        </span>
      ),
    },
  ]

  return (
    <div style={{ padding: 24, maxWidth: 1000, margin: '0 auto' }}>
      <Button
        type="text"
        icon={<IconArrowLeft />}
        onClick={() => navigate('/tools')}
        style={{ marginBottom: 16 }}
      >
        返回工具箱
      </Button>
      <h2 style={{ margin: '0 0 24px', color: '#111827' }}>
        ❄️ 制冷方案对比
      </h2>

      <Card title="输入参数" style={{ marginBottom: 24 }}>
        <Form form={form} layout="inline" onSubmit={handleCompare}>
          <FormItem
            label="IT负载 (kW)"
            field="it_load_kw"
            rules={[{ required: true, message: '请输入IT负载' }]}
          >
            <InputNumber placeholder="1000" min={1} />
          </FormItem>
          <FormItem
            label="所在区域"
            field="location"
            rules={[{ required: true, message: '请选择区域' }]}
          >
            <Select placeholder="选择区域" style={{ width: 120 }}>
              {REGIONS.map((r) => (
                <Select.Option key={r} value={r}>
                  {r}
                </Select.Option>
              ))}
            </Select>
          </FormItem>
          <FormItem label="预算上限(百万元)" field="budget_million_cny">
            <InputNumber placeholder="可选" min={0} />
          </FormItem>
          <FormItem>
            <Button type="primary" htmlType="submit" loading={loading}>
              {loading ? '分析中...' : '开始对比'}
            </Button>
          </FormItem>
        </Form>
      </Card>

      {result && (
        <>
          <Alert
            type="success"
            content={
              <span>
                推荐方案：<strong>{result.recommended_scheme}</strong> —{' '}
                {result.recommendation_reason}
              </span>
            }
            style={{ marginBottom: 16 }}
          />

          <Card title="方案对比" style={{ marginBottom: 16 }}>
            <Table
              columns={columns}
              data={result.schemes}
              rowKey="scheme_name"
              pagination={false}
              rowClassName={(row: CoolingScheme) =>
                row.recommended ? 'recommended-row' : ''
              }
            />
          </Card>

          <Row gutter={[16, 16]}>
            {result.schemes.map((scheme) => (
              <Col key={scheme.scheme_name} xs={24} md={12}>
                <Card
                  title={
                    <span>
                      {scheme.scheme_name}
                      {scheme.recommended && (
                        <Tag color="green" style={{ marginLeft: 8 }}>
                          推荐
                        </Tag>
                      )}
                    </span>
                  }
                >
                  <Row gutter={16}>
                    <Col span={12}>
                      <div
                        style={{
                          fontWeight: 600,
                          color: '#10B981',
                          marginBottom: 8,
                        }}
                      >
                        优点
                      </div>
                      {scheme.pros.map((p, i) => (
                        <div
                          key={i}
                          style={{ marginBottom: 4, fontSize: 13, color: '#374151' }}
                        >
                          ✅ {p}
                        </div>
                      ))}
                    </Col>
                    <Col span={12}>
                      <div
                        style={{
                          fontWeight: 600,
                          color: '#ef4444',
                          marginBottom: 8,
                        }}
                      >
                        缺点
                      </div>
                      {scheme.cons.map((c, i) => (
                        <div
                          key={i}
                          style={{ marginBottom: 4, fontSize: 13, color: '#374151' }}
                        >
                          ⚠️ {c}
                        </div>
                      ))}
                    </Col>
                  </Row>
                </Card>
              </Col>
            ))}
          </Row>
        </>
      )}
    </div>
  )
}
