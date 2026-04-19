import { useState } from 'react'
import {
  Form,
  InputNumber,
  Select,
  Button,
  Card,
  Statistic,
  Grid,
  Message,
  Alert,
  Progress,
} from '@arco-design/web-react'
import { IconArrowLeft } from '@arco-design/web-react/icon'
import { useNavigate } from 'react-router-dom'
import { energyApi, CarbonResult } from '@/api/energy'

const { Row, Col } = Grid
const FormItem = Form.Item

const REGIONS = ['华北', '东北', '华东', '华中', '西北', '华南', '西南']

export default function CarbonEstimator() {
  const navigate = useNavigate()
  const [form] = Form.useForm()
  const [result, setResult] = useState<CarbonResult | null>(null)
  const [loading, setLoading] = useState(false)

  async function handleEstimate() {
    const values = await form.validate()
    setLoading(true)
    try {
      const data = await energyApi.estimateCarbon({
        name: '碳排放估算',
        ...values,
      })
      setResult(data as CarbonResult)
    } catch {
      Message.error('估算失败')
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
      <h2 style={{ margin: '0 0 24px', color: '#111827' }}>🌱 碳排放估算</h2>

      <Card title="输入参数" style={{ marginBottom: 24 }}>
        <Form form={form} layout="inline" onSubmit={handleEstimate}>
          <FormItem
            label="年用电量 (kWh)"
            field="annual_kwh"
            rules={[{ required: true, message: '请输入年用电量' }]}
          >
            <InputNumber placeholder="8760000" min={1} />
          </FormItem>
          <FormItem
            label="所在区域"
            field="region"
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
          <FormItem label="光伏装机 (kW)" field="pv_capacity_kw">
            <InputNumber placeholder="0" min={0} />
          </FormItem>
          <FormItem>
            <Button type="primary" htmlType="submit" loading={loading}>
              {loading ? '估算中...' : '开始估算'}
            </Button>
          </FormItem>
        </Form>
      </Card>

      {result && (
        <>
          {/* Key Stats */}
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={6}>
              <Card>
                <Statistic
                  title="毛碳排放 (吨CO₂)"
                  value={result.gross_carbon_tons}
                  precision={2}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="光伏减排 (吨CO₂)"
                  value={result.pv_reduction_tons}
                  precision={2}
                  valueStyle={{ color: '#10B981' }}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="净碳排放 (吨CO₂)"
                  value={result.net_carbon_tons}
                  precision={2}
                />
              </Card>
            </Col>
            <Col span={6}>
              <Card>
                <Statistic
                  title="等效树木 (棵)"
                  value={result.equivalent_trees}
                />
              </Card>
            </Col>
          </Row>

          {/* Additional Stats */}
          <Row gutter={16} style={{ marginBottom: 16 }}>
            <Col span={8}>
              <Card>
                <Statistic
                  title="碳排放强度 (tCO₂/MWh)"
                  value={result.carbon_intensity}
                  precision={4}
                />
              </Card>
            </Col>
            <Col span={8}>
              <Card>
                <Statistic
                  title="等效汽车 (辆/年)"
                  value={result.equivalent_cars}
                />
              </Card>
            </Col>
            <Col span={8}>
              <Card>
                <Statistic
                  title="电网排放因子 (tCO₂/MWh)"
                  value={result.emission_factor}
                  precision={4}
                />
              </Card>
            </Col>
          </Row>

          {/* Reduction Potential */}
          {Object.keys(result.reduction_potential).length > 0 && (
            <Card title="减排潜力分析" style={{ marginBottom: 16 }}>
              {Object.entries(result.reduction_potential).map(
                ([measure, reduction]) => {
                  const pct =
                    result.gross_carbon_tons > 0
                      ? Math.min(
                          100,
                          (reduction / result.gross_carbon_tons) * 100
                        )
                      : 0
                  return (
                    <div key={measure} style={{ marginBottom: 20 }}>
                      <div
                        style={{
                          display: 'flex',
                          justifyContent: 'space-between',
                          marginBottom: 6,
                        }}
                      >
                        <span style={{ color: '#374151', fontWeight: 500 }}>
                          {measure}
                        </span>
                        <span
                          style={{ color: '#10B981', fontWeight: 600 }}
                        >
                          减少 {(reduction as number).toFixed(2)} 吨CO₂
                        </span>
                      </div>
                      <Progress
                        percent={Math.round(pct)}
                        color="#10B981"
                      />
                    </div>
                  )
                }
              )}
            </Card>
          )}

          {/* Summary */}
          <Alert
            type="info"
            content={`该数据中心年用电 ${(result.annual_kwh / 1e6).toFixed(2)} 百万度，相当于 ${result.equivalent_cars} 辆汽车的年排放量。电网排放因子：${result.emission_factor} tCO₂/MWh（${result.region}电网）`}
          />
        </>
      )}
    </div>
  )
}
