/**
 * Research progress tracker — shows phase-by-phase SSE progress.
 */
import { FC } from 'react'
import { Steps, Progress, Tag } from '@arco-design/web-react'
import './ResearchProgress.css'

const { Step } = Steps

export interface ResearchPhase {
  key: string
  name: string
  status: 'pending' | 'running' | 'done' | 'error'
  detail?: string
}

interface ResearchProgressProps {
  phases: ResearchPhase[]
  currentPhaseKey: string
  qualityScore?: number
  isRunning?: boolean
}

const PHASE_ORDER = [
  'architect',
  'scout',
  'analyst',
  'wizard',
  'writer',
  'critic',
]

function stepStatus(
  phase: ResearchPhase,
): 'finish' | 'process' | 'wait' | 'error' {
  if (phase.status === 'done') return 'finish'
  if (phase.status === 'running') return 'process'
  if (phase.status === 'error') return 'error'
  return 'wait'
}

export const ResearchProgress: FC<ResearchProgressProps> = ({
  phases,
  currentPhaseKey,
  qualityScore,
  isRunning = false,
}) => {
  const doneCount = phases.filter((p) => p.status === 'done').length
  const percent = phases.length > 0
    ? Math.round((doneCount / phases.length) * 100)
    : 0

  const currentIdx = phases.findIndex((p) => p.key === currentPhaseKey)

  return (
    <div className="research-progress">
      <div className="research-progress__header">
        <span className="research-progress__title">
          {isRunning ? '🔬 深度研究进行中...' : '✅ 深度研究完成'}
        </span>
        {qualityScore != null && qualityScore > 0 && (
          <Tag color="green">质量评分: {qualityScore.toFixed(1)}</Tag>
        )}
      </div>

      <Progress
        percent={percent}
        color="#10B981"
        size="small"
        style={{ marginBottom: 12 }}
      />

      <Steps
        direction="vertical"
        current={currentIdx >= 0 ? currentIdx : 0}
        size="small"
      >
        {phases.map((phase) => (
          <Step
            key={phase.key}
            title={phase.name}
            description={phase.detail}
            status={stepStatus(phase)}
          />
        ))}
      </Steps>
    </div>
  )
}

/**
 * Default phase definitions — used to initialise research state.
 */
export const DEFAULT_PHASES: ResearchPhase[] = [
  { key: 'architect', name: '研究规划', status: 'pending' },
  { key: 'scout',     name: '信息检索', status: 'pending' },
  { key: 'analyst',  name: '数据分析', status: 'pending' },
  { key: 'wizard',   name: '知识综合', status: 'pending' },
  { key: 'writer',   name: '报告撰写', status: 'pending' },
  { key: 'critic',   name: '质量评审', status: 'pending' },
]
