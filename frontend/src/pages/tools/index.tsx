import { useNavigate } from 'react-router-dom'
import { Card, Grid } from '@arco-design/web-react'

const { Row, Col } = Grid

const tools = [
  {
    key: 'pue',
    emoji: '⚡',
    title: 'PUE 计算器',
    description:
      '输入各环节功耗，计算数据中心电能利用效率（PUE/DCiE），获取行业评级和优化建议',
    color: '#10B981',
    href: '/tools/pue',
  },
  {
    key: 'cooling',
    emoji: '❄️',
    title: '制冷方案对比',
    description:
      '对比风冷、水冷、液冷、自然冷却方案的PUE贡献、5年TCO和适用性，智能推荐最优方案',
    color: '#6366F1',
    href: '/tools/cooling',
  },
  {
    key: 'carbon',
    emoji: '🌱',
    title: '碳排放估算',
    description:
      '基于区域电网排放因子估算数据中心碳足迹，模拟光伏减排效果，提供减碳路径建议',
    color: '#F59E0B',
    href: '/tools/carbon',
  },
]

export default function ToolsIndex() {
  const navigate = useNavigate()

  return (
    <div style={{ padding: 32 }}>
      <h2 style={{ marginBottom: 8, color: '#111827' }}>🔧 能效工具箱</h2>
      <p style={{ color: '#6b7280', marginBottom: 32 }}>
        数据中心能效优化专业计算工具，助力实现绿色低碳目标
      </p>
      <Row gutter={[24, 24]}>
        {tools.map((tool) => (
          <Col key={tool.key} xs={24} md={8}>
            <Card
              hoverable
              onClick={() => navigate(tool.href)}
              style={{
                cursor: 'pointer',
                borderTop: `3px solid ${tool.color}`,
                height: '100%',
              }}
            >
              <div style={{ fontSize: 40, marginBottom: 12 }}>
                {tool.emoji}
              </div>
              <h3 style={{ margin: '0 0 8px', color: '#111827' }}>
                {tool.title}
              </h3>
              <p
                style={{
                  color: '#6b7280',
                  fontSize: 14,
                  lineHeight: 1.6,
                  margin: 0,
                }}
              >
                {tool.description}
              </p>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  )
}
