import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ConfigProvider } from '@arco-design/web-react'
import zhCN from '@arco-design/web-react/es/locale/zh-CN'
import AppLayout from '@/layouts/AppLayout'
import AuthGuard from '@/components/AuthGuard'
import Login from '@/pages/Login'
import Home from '@/pages/Home'
import NewChat from '@/pages/NewChat'
import ChatPage from '@/pages/chat'
import Knowledge from '@/pages/Knowledge'
import MemoryPage from '@/pages/Memory'
import ToolsIndex from '@/pages/tools'
import PueCalculator from '@/pages/tools/PueCalculator'
import CoolingCompare from '@/pages/tools/CoolingCompare'
import CarbonEstimator from '@/pages/tools/CarbonEstimator'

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
            <Route path="knowledge" element={<Knowledge />} />
            <Route path="memory" element={<MemoryPage />} />
            <Route path="tools" element={<ToolsIndex />} />
            <Route path="tools/pue" element={<PueCalculator />} />
            <Route path="tools/cooling" element={<CoolingCompare />} />
            <Route path="tools/carbon" element={<CarbonEstimator />} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </ConfigProvider>
  )
}

export default App
