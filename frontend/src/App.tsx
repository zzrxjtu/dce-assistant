import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider } from '@arco-design/web-react'
import zhCN from '@arco-design/web-react/es/locale/zh-CN'
import AppLayout from '@/layouts/AppLayout'
import AuthGuard from '@/components/AuthGuard'
import Login from '@/pages/Login'
import Home from '@/pages/Home'
import NewChat from '@/pages/NewChat'
import ChatPage from '@/pages/chat'

// Placeholder pages for future phases
const PlaceholderPage = ({ title }: { title: string }) => (
  <div className="flex flex-col items-center justify-center h-full text-center p-12">
    <div className="text-6xl mb-6">🚧</div>
    <h2 className="text-2xl font-semibold text-gray-700 mb-2">{title}</h2>
    <p className="text-gray-500">该功能正在开发中，敬请期待</p>
  </div>
)

function App() {
  return (
    <ConfigProvider
      locale={zhCN}
      componentConfig={{
        Button: { type: 'primary' },
      }}
      theme={{
        token: {
          colorPrimary: '#10B981',
        },
      }}
    >
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route
            path="/"
            element={
              <AuthGuard>
                <AppLayout />
              </AuthGuard>
            }
          >
            <Route index element={<Home />} />
            <Route path="chat" element={<NewChat />} />
            <Route path="chat/:id" element={<ChatPage />} />
            <Route
              path="knowledge"
              element={<PlaceholderPage title="知识库管理" />}
            />
            <Route
              path="memory"
              element={<PlaceholderPage title="记忆库" />}
            />
            <Route
              path="tools"
              element={<PlaceholderPage title="能效工具箱" />}
            />
            <Route
              path="tools/pue"
              element={<PlaceholderPage title="PUE 计算器" />}
            />
            <Route
              path="tools/cooling"
              element={<PlaceholderPage title="制冷方案对比" />}
            />
            <Route
              path="tools/carbon"
              element={<PlaceholderPage title="碳排放估算" />}
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  )
}

export default App
