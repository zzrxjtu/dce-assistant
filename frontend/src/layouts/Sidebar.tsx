import { useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { Menu, Tooltip } from '@arco-design/web-react'
import {
  IconHome,
  IconMessage,
  IconBook,
  IconStorage,
  IconTool,
  IconDashboard,
  IconThunderbolt,
  IconCloud,
  IconClockCircle,
} from '@arco-design/web-react/icon'
import SessionDrawer from '@/components/SessionDrawer'

const { Item: MenuItem, SubMenu } = Menu

interface SidebarProps {
  collapsed?: boolean
}

export default function Sidebar({ collapsed }: SidebarProps) {
  const location = useLocation()
  const navigate = useNavigate()
  const [drawerVisible, setDrawerVisible] = useState(false)

  const getSelectedKey = () => {
    const path = location.pathname
    if (path.startsWith('/chat/') && path.length > 6) return '/chat/:id'
    if (path === '/chat') return '/chat'
    if (path.startsWith('/knowledge')) return '/knowledge'
    if (path.startsWith('/memory')) return '/memory'
    if (path === '/tools/pue') return '/tools/pue'
    if (path === '/tools/cooling') return '/tools/cooling'
    if (path === '/tools/carbon') return '/tools/carbon'
    if (path.startsWith('/tools')) return '/tools'
    return '/'
  }

  const getOpenKeys = () => {
    if (location.pathname.startsWith('/tools')) return ['/tools']
    return []
  }

  return (
    <div className="flex flex-col h-full">
      {/* Session history drawer */}
      <SessionDrawer visible={drawerVisible} onClose={() => setDrawerVisible(false)} />

      <Menu
        selectedKeys={[getSelectedKey()]}
        defaultOpenKeys={getOpenKeys()}
        style={{
          width: '100%',
          border: 'none',
          backgroundColor: 'transparent',
        }}
        onClickMenuItem={(key) => {
          if (key === '/chat/:id') return
          navigate(key)
        }}
      >
        <MenuItem key="/" style={{ marginTop: 8 }}>
          <IconHome />
          {!collapsed && <span>首页</span>}
        </MenuItem>

        <MenuItem key="/chat">
          <IconMessage />
          {!collapsed && <span>新对话</span>}
        </MenuItem>

        {/* History drawer trigger (not a nav item, so handled separately) */}
        <div
          onClick={() => setDrawerVisible(true)}
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: collapsed ? '7px 14px' : '7px 20px',
            cursor: 'pointer',
            borderRadius: 4,
            color: '#4e5969',
            fontSize: 14,
            transition: 'background 0.1s',
          }}
          className="hover:bg-gray-50"
        >
          <Tooltip content={collapsed ? '对话历史' : undefined} position="right">
            <IconClockCircle style={{ fontSize: 16, flexShrink: 0 }} />
          </Tooltip>
          {!collapsed && <span>对话历史</span>}
        </div>

        <MenuItem key="/knowledge">
          <IconBook />
          {!collapsed && <span>知识库</span>}
        </MenuItem>

        <MenuItem key="/memory">
          <IconStorage />
          {!collapsed && <span>记忆库</span>}
        </MenuItem>

        {!collapsed ? (
          <SubMenu
            key="/tools"
            title={
              <span>
                <IconTool />
                <span style={{ marginLeft: 8 }}>能效工具箱</span>
              </span>
            }
          >
            <MenuItem key="/tools/pue">
              <IconDashboard />
              <span>PUE 计算器</span>
            </MenuItem>
            <MenuItem key="/tools/cooling">
              <IconThunderbolt />
              <span>制冷方案对比</span>
            </MenuItem>
            <MenuItem key="/tools/carbon">
              <IconCloud />
              <span>碳排放估算</span>
            </MenuItem>
          </SubMenu>
        ) : (
          <MenuItem key="/tools">
            <IconTool />
          </MenuItem>
        )}
      </Menu>
    </div>
  )
}
