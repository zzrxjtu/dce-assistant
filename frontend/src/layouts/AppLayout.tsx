import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Layout } from '@arco-design/web-react'
import Sidebar from './Sidebar'
import TopNav from './TopNav'

const { Sider, Header, Content } = Layout

export default function AppLayout() {
  const [collapsed, setCollapsed] = useState(false)

  return (
    <Layout className="h-screen overflow-hidden">
      {/* Top navigation */}
      <Header className="!p-0 !h-14" style={{ zIndex: 100 }}>
        <TopNav
          collapsed={collapsed}
          onToggleCollapse={() => setCollapsed((c) => !c)}
        />
      </Header>

      <Layout className="flex-1 overflow-hidden">
        {/* Left sidebar */}
        <Sider
          collapsed={collapsed}
          collapsible
          trigger={null}
          breakpoint="xl"
          width={220}
          collapsedWidth={56}
          style={{
            borderRight: '1px solid #e5e7eb',
            backgroundColor: '#ffffff',
            overflow: 'auto',
          }}
        >
          <Sidebar collapsed={collapsed} />
        </Sider>

        {/* Main content */}
        <Content
          className="overflow-auto"
          style={{ backgroundColor: '#f8fafc' }}
        >
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
