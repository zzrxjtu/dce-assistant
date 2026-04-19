import { useNavigate } from 'react-router-dom'
import {
  Space,
  Avatar,
  Dropdown,
  Menu,
  Button,
  Typography,
} from '@arco-design/web-react'
import {
  IconMenuFold,
  IconMenuUnfold,
  IconUser,
  IconPoweroff,
} from '@arco-design/web-react/icon'
import { useAuthStore } from '@/stores/useAuthStore'

interface TopNavProps {
  collapsed: boolean
  onToggleCollapse: () => void
}

export default function TopNav({ collapsed, onToggleCollapse }: TopNavProps) {
  const navigate = useNavigate()
  const { user, logout } = useAuthStore()

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  const dropdownMenu = (
    <Menu>
      <Menu.Item key="profile" onClick={() => navigate('/')}>
        <Space>
          <IconUser />
          个人信息
        </Space>
      </Menu.Item>
      <Menu.Item key="logout" onClick={handleLogout}>
        <Space>
          <IconPoweroff />
          退出登录
        </Space>
      </Menu.Item>
    </Menu>
  )

  return (
    <div
      className="flex items-center justify-between px-4 h-14 bg-white"
      style={{ borderBottom: '1px solid #e5e7eb' }}
    >
      {/* Left: collapse button + logo */}
      <Space size={12} align="center">
        <Button
          type="text"
          icon={collapsed ? <IconMenuUnfold /> : <IconMenuFold />}
          onClick={onToggleCollapse}
          style={{ color: '#6b7280' }}
        />
        <Space size={8} align="center">
          {/* Logo mark */}
          <div
            className="flex items-center justify-center w-8 h-8 rounded-lg text-white text-sm font-bold"
            style={{ background: 'linear-gradient(135deg, #10B981, #059669)' }}
          >
            DC
          </div>
          <Typography.Text
            className="hidden sm:block"
            style={{
              fontSize: 16,
              fontWeight: 600,
              color: '#0f172a',
              letterSpacing: '-0.02em',
            }}
          >
            DCE Assistant
          </Typography.Text>
          <Typography.Text
            className="hidden md:block"
            style={{ fontSize: 12, color: '#94a3b8' }}
          >
            数据中心能效优化研究助手
          </Typography.Text>
        </Space>
      </Space>

      {/* Right: user avatar + dropdown */}
      <Dropdown droplist={dropdownMenu} position="br" trigger="click">
        <div className="flex items-center gap-2 cursor-pointer px-2 py-1 rounded-lg hover:bg-gray-50 transition-colors">
          <Avatar
            size={32}
            style={{ backgroundColor: '#10B981', cursor: 'pointer' }}
          >
            {user?.username?.[0]?.toUpperCase() ?? 'U'}
          </Avatar>
          <span className="hidden sm:block text-sm text-gray-700 font-medium">
            {user?.username ?? '用户'}
          </span>
        </div>
      </Dropdown>
    </div>
  )
}
