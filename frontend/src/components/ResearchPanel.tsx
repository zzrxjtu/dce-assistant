/**
 * Research detail panel — tabbed view of search results, data points,
 * knowledge graph entities, and the final report.
 */
import { FC } from 'react'
import { Tabs, Table, Tag, Empty } from '@arco-design/web-react'
import { MarkdownRenderer } from './MarkdownRenderer'
import './ResearchPanel.css'

const { TabPane } = Tabs

// ── Types ─────────────────────────────────────────────────────────────────────

export interface SearchResultItem {
  title: string
  url: string
  snippet: string
}

export interface SearchGroup {
  query: string
  results: SearchResultItem[]
}

export interface DataPoint {
  metric: string
  value: string
  unit: string
  source: string
}

export interface ChartSpec {
  title: string
  type: string
  description: string
  data: unknown
}

export interface EntityItem {
  name: string
  type: string
  description: string
}

export interface RelationshipItem {
  source: string
  target: string
  relation: string
}

interface ResearchPanelProps {
  searchResults: SearchGroup[]
  dataPoints: DataPoint[]
  charts: ChartSpec[]
  entities: EntityItem[]
  relationships: RelationshipItem[]
  report: string
  synthesis: string
}

// ── Column definitions for the data-points table ──────────────────────────────

const DATA_COLUMNS = [
  { title: '指标', dataIndex: 'metric', width: 160 },
  { title: '数值', dataIndex: 'value', width: 100 },
  { title: '单位', dataIndex: 'unit', width: 80 },
  { title: '来源', dataIndex: 'source' },
]

// ── Component ─────────────────────────────────────────────────────────────────

export const ResearchPanel: FC<ResearchPanelProps> = ({
  searchResults,
  dataPoints,
  charts,
  entities,
  relationships,
  report,
  synthesis,
}) => {
  const totalResults = searchResults.reduce(
    (acc, g) => acc + g.results.length,
    0,
  )

  return (
    <div className="research-panel">
      <Tabs defaultActiveTab="report" size="small">
        {/* ── Report tab ─────────────────────────────────────────────────── */}
        <TabPane key="report" title="研究报告">
          {report ? (
            <div className="research-panel__report">
              <MarkdownRenderer content={report} />
            </div>
          ) : (
            <Empty
              className="research-panel__empty"
              description="报告生成中，请稍候..."
            />
          )}
        </TabPane>

        {/* ── Search results tab ─────────────────────────────────────────── */}
        <TabPane
          key="search"
          title={`搜索结果 (${totalResults})`}
        >
          {searchResults.length === 0 ? (
            <Empty className="research-panel__empty" description="暂无搜索结果" />
          ) : (
            searchResults.map((group, gi) => (
              <div key={gi} className="research-panel__search-group">
                <div className="research-panel__search-query">
                  🔍 {group.query}
                </div>
                {group.results.map((r, ri) => (
                  <div key={ri} className="research-panel__search-item">
                    <a href={r.url} target="_blank" rel="noreferrer">
                      {r.title}
                    </a>
                    <p>{r.snippet}</p>
                  </div>
                ))}
              </div>
            ))
          )}
        </TabPane>

        {/* ── Data points tab ────────────────────────────────────────────── */}
        <TabPane key="data" title={`数据点 (${dataPoints.length})`}>
          {dataPoints.length === 0 ? (
            <Empty className="research-panel__empty" description="暂无提取到的数据点" />
          ) : (
            <Table
              data={dataPoints.map((d, i) => ({ ...d, key: i }))}
              columns={DATA_COLUMNS}
              pagination={false}
              size="small"
              style={{ padding: '0 12px 12px' }}
            />
          )}
          {charts.length > 0 && (
            <div className="research-panel__charts">
              <div className="research-panel__charts-title">💡 图表建议</div>
              {charts.map((c, i) => (
                <div key={i} className="research-panel__chart-item">
                  <span className="research-panel__chart-name">
                    {c.title}
                  </span>
                  <Tag color="arcoblue" size="small">
                    {c.type}
                  </Tag>
                  <span className="research-panel__chart-desc">
                    {c.description}
                  </span>
                </div>
              ))}
            </div>
          )}
        </TabPane>

        {/* ── Knowledge graph tab ────────────────────────────────────────── */}
        <TabPane key="graph" title={`知识图谱 (${entities.length})`}>
          {entities.length === 0 ? (
            <Empty className="research-panel__empty" description="知识图谱构建中..." />
          ) : (
            <div className="research-panel__entities">
              {entities.map((e, i) => (
                <div key={i} className="research-panel__entity">
                  <Tag color="arcoblue" size="small">
                    {e.type}
                  </Tag>
                  <span className="research-panel__entity-name">{e.name}</span>
                  <span className="research-panel__entity-desc">
                    {e.description}
                  </span>
                </div>
              ))}
            </div>
          )}

          {relationships.length > 0 && (
            <div className="research-panel__relationships">
              <div className="research-panel__section-title">🔗 实体关系</div>
              {relationships.map((r, i) => (
                <div key={i} className="research-panel__relation">
                  <span className="research-panel__relation-source">
                    {r.source}
                  </span>
                  <span className="research-panel__relation-arrow">→</span>
                  <Tag color="green" size="small">
                    {r.relation}
                  </Tag>
                  <span className="research-panel__relation-target">
                    {r.target}
                  </span>
                </div>
              ))}
            </div>
          )}

          {synthesis && (
            <div className="research-panel__synthesis">
              <div className="research-panel__section-title">📝 综合分析</div>
              <p>{synthesis}</p>
            </div>
          )}
        </TabPane>
      </Tabs>
    </div>
  )
}
