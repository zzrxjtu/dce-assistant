import { useNavigate } from 'react-router-dom'
import { Typography, Grid, Card, Space } from '@arco-design/web-react'
import {
  IconMessage,
  IconBook,
  IconStorage,
  IconDashboard,
  IconThunderbolt,
  IconCloud,
} from '@arco-design/web-react/icon'
import { useAuthStore } from '@/stores/useAuthStore'

const { Title, Text } = Typography
const { Row, Col } = Grid

interface QuickCard {
  icon: React.ReactNode
  title: string
  desc: string
  path: string
  color: string
  bg: string
}

const QUICK_CARDS: QuickCard[] = [
  {
    icon: <IconMessage style={{ fontSize: 24 }} />,
    title: '开始对话',
    desc: '与 AI 助手探讨数据中心能效优化方案',
    path: '/chat',
    color: '#10B981',
    bg: '#ecfdf5',
  },
  {
    icon: <IconBook style={{ fontSize: 24 }} />,
    title: '知识库管理',
    desc: '上传行业标准、技术文档，构建专属知识库',
    path: '/knowledge',
    color: '#6366F1',
    bg: '#eef2ff',
  },
  {
    icon: <IconStorage style={{ fontSize: 24 }} />,
    title: '记忆库',
    desc: '查看和管理 AI 记住的重要信息',
    path: '/memory',
    color: '#F59E0B',
    bg: '#fffbeb',
  },
  {
    icon: <IconDashboard style={{ fontSize: 24 }} />,
    title: 'PUE 计算器',
    desc: '精确计算数据中心电能利用效率指标',
    path: '/tools/pue',
    color: '#EF4444',
    bg: '#fef2f2',
  },
  {
    icon: <IconThunderbolt style={{ fontSize: 24 }} />,
    title: '制冷方案对比',
    desc: '比较风冷、液冷等不同制冷技术的效能',
    path: '/tools/cooling',
    color: '#3B82F6',
    bg: '#eff6ff',
  },
  {
    icon: <IconCloud style={{ fontSize: 24 }} />,
    title: '碳排放估算',
    desc: '估算数据中心碳排放量，助力绿色低碳运营',
    path: '/tools/carbon',
    color: '#10B981',
    bg: '#f0fdf4',
  },
]

const SUGGESTED_QUESTIONS = [
  '数据中心 PUE 优化策略有哪些？',
  '液冷技术的优缺点分析',
  '如何降低数据中心碳排放？',
  'GB 40879 标准要求解读',
  '自然冷却技术适用场景',
  'AI 算力中心能耗优化实践',
]

export default function Home() {
  const navigate = useNavigate()
  const user = useAuthStore((s) => s.user)

  const handleQuestion = (q: string) => {
    navigate('/chat', { state: { initialQuestion: q } })
  }

  return (
    <div className="max-w-5xl mx-auto px-6 py-10">
      {/* Welcome header */}
      <div className="mb-10 text-center">
        <div
          className="inline-flex items-center justify-center w-16 h-16 rounded-2xl text-white text-2xl font-bold mb-4"
          style={{ background: 'linear-gradient(135deg, #10B981, #059669)' }}
        >
          DC
        </div>
        <Title heading={2} style={{ margin: '0 0 8px', color: '#0f172a' }}>
          你好，{user?.username ?? '用户'} 👋
        </Title>
        <Text type="secondary" style={{ fontSize: 16 }}>
          欢迎使用数据中心能效优化研究助手，我能帮你分析能效、优化方案、解读标准
        </Text>
      </div>

      {/* Quick action cards */}
      <div className="mb-10">
        <Text
          bold
          style={{ fontSize: 15, color: '#374151', display: 'block', marginBottom: 16 }}
        >
          快捷入口
        </Text>
        <Row gutter={[16, 16]}>
          {QUICK_CARDS.map((card) => (
            <Col key={card.path} xs={24} sm={12} lg={8}>
              <Card
                hoverable
                className="cursor-pointer transition-all duration-200"
                style={{ borderRadius: 12, border: '1px solid #f1f5f9' }}
                onClick={() => navigate(card.path)}
              >
                <div className="flex items-start gap-4">
                  <div
                    className="flex-shrink-0 flex items-center justify-center w-12 h-12 rounded-xl"
                    style={{ backgroundColor: card.bg, color: card.color }}
                  >
                    {card.icon}
                  </div>
                  <div className="flex-1 min-w-0">
                    <div
                      className="font-semibold text-sm mb-1"
                      style={{ color: '#0f172a' }}
                    >
                      {card.title}
                    </div>
                    <div
                      className="text-xs leading-relaxed"
                      style={{ color: '#64748b' }}
                    >
                      {card.desc}
                    </div>
                  </div>
                </div>
              </Card>
            </Col>
          ))}
        </Row>
      </div>

      {/* Suggested questions */}
      <div>
        <Text
          bold
          style={{ fontSize: 15, color: '#374151', display: 'block', marginBottom: 16 }}
        >
          热门问题
        </Text>
        <div className="flex flex-wrap gap-3">
          {SUGGESTED_QUESTIONS.map((q) => (
            <button
              key={q}
              onClick={() => handleQuestion(q)}
              className="px-4 py-2 text-sm rounded-full border transition-all duration-150 cursor-pointer"
              style={{
                borderColor: '#d1fae5',
                backgroundColor: '#f0fdf4',
                color: '#065f46',
                fontFamily: 'inherit',
              }}
              onMouseEnter={(e) => {
                ;(e.target as HTMLElement).style.backgroundColor = '#d1fae5'
                ;(e.target as HTMLElement).style.borderColor = '#6ee7b7'
              }}
              onMouseLeave={(e) => {
                ;(e.target as HTMLElement).style.backgroundColor = '#f0fdf4'
                ;(e.target as HTMLElement).style.borderColor = '#d1fae5'
              }}
            >
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Stats bar */}
      <div
        className="mt-12 p-5 rounded-2xl border"
        style={{ backgroundColor: '#f8fafc', borderColor: '#e2e8f0' }}
      >
        <Row gutter={16}>
          {[
            { label: '国家标准', value: 'GB 40879', sub: '数据中心能效限定值' },
            { label: '行业基准', value: 'PUE ≤ 1.3', sub: '绿色数据中心目标' },
            { label: '技术路线', value: '液冷优先', sub: '高密度算力推荐方案' },
            { label: '碳中和', value: '2060 目标', sub: '国家双碳战略要求' },
          ].map((item) => (
            <Col key={item.label} xs={12} sm={6}>
              <div className="text-center">
                <div
                  className="text-lg font-bold"
                  style={{ color: '#10B981' }}
                >
                  {item.value}
                </div>
                <div
                  className="text-xs mt-1"
                  style={{ color: '#64748b' }}
                >
                  {item.label}
                </div>
                <div
                  className="text-xs"
                  style={{ color: '#94a3b8' }}
                >
                  {item.sub}
                </div>
              </div>
            </Col>
          ))}
        </Row>
      </div>
    </div>
  )
}
