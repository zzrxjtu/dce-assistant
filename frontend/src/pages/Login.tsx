import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Form,
  Input,
  Button,
  Tabs,
  Typography,
  Space,
  Message,
} from '@arco-design/web-react'
import { IconUser, IconLock, IconEmail } from '@arco-design/web-react/icon'
import { login as apiLogin, register as apiRegister } from '@/api/auth'
import { useAuthStore } from '@/stores/useAuthStore'

const { TabPane } = Tabs
const { Title, Text } = Typography

interface LoginFields {
  username: string
  password: string
}

interface RegisterFields {
  username: string
  email: string
  password: string
  confirmPassword: string
}

export default function Login() {
  const navigate = useNavigate()
  const { login } = useAuthStore()
  const [activeTab, setActiveTab] = useState('login')
  const [loginLoading, setLoginLoading] = useState(false)
  const [registerLoading, setRegisterLoading] = useState(false)

  const [loginForm] = Form.useForm<LoginFields>()
  const [registerForm] = Form.useForm<RegisterFields>()

  const handleLogin = async (values: LoginFields) => {
    setLoginLoading(true)
    try {
      const res = await apiLogin({
        username: values.username,
        password: values.password,
      })
      login(res.access_token, res.user)
      Message.success('登录成功，欢迎回来！')
      navigate('/', { replace: true })
    } catch (err) {
      Message.error((err as Error).message || '登录失败，请检查用户名和密码')
    } finally {
      setLoginLoading(false)
    }
  }

  const handleRegister = async (values: RegisterFields) => {
    if (values.password !== values.confirmPassword) {
      Message.error('两次输入的密码不一致')
      return
    }
    setRegisterLoading(true)
    try {
      const res = await apiRegister({
        username: values.username,
        email: values.email,
        password: values.password,
      })
      login(res.access_token, res.user)
      Message.success('注册成功，欢迎使用 DCE Assistant！')
      navigate('/', { replace: true })
    } catch (err) {
      Message.error((err as Error).message || '注册失败，请稍后重试')
    } finally {
      setRegisterLoading(false)
    }
  }

  return (
    <div
      className="min-h-screen flex items-center justify-center"
      style={{
        background: 'linear-gradient(135deg, #ecfdf5 0%, #eff6ff 50%, #f0fdf4 100%)',
      }}
    >
      {/* Background decoration */}
      <div
        className="absolute top-0 left-0 w-full h-full overflow-hidden pointer-events-none"
        aria-hidden
      >
        <div
          className="absolute -top-40 -right-40 w-96 h-96 rounded-full opacity-20"
          style={{ backgroundColor: '#10B981' }}
        />
        <div
          className="absolute -bottom-32 -left-32 w-80 h-80 rounded-full opacity-20"
          style={{ backgroundColor: '#6366F1' }}
        />
      </div>

      {/* Card */}
      <div
        className="relative bg-white rounded-2xl shadow-xl p-8 w-full"
        style={{ maxWidth: 440 }}
      >
        {/* Logo + title */}
        <div className="text-center mb-8">
          <div
            className="inline-flex items-center justify-center w-14 h-14 rounded-2xl text-white text-xl font-bold mb-4"
            style={{ background: 'linear-gradient(135deg, #10B981, #059669)' }}
          >
            DC
          </div>
          <Title heading={4} style={{ margin: 0, color: '#0f172a' }}>
            DCE Assistant
          </Title>
          <Text type="secondary" style={{ fontSize: 13 }}>
            数据中心能效优化研究助手
          </Text>
        </div>

        {/* Tabs */}
        <Tabs
          activeTab={activeTab}
          onChange={setActiveTab}
          tabBarStyle={{ marginBottom: 24 }}
        >
          {/* Login tab */}
          <TabPane key="login" title="登录">
            <Form
              form={loginForm}
              layout="vertical"
              onSubmit={handleLogin}
              autoComplete="off"
            >
              <Form.Item
                field="username"
                label="用户名"
                rules={[{ required: true, message: '请输入用户名' }]}
              >
                <Input
                  prefix={<IconUser />}
                  placeholder="请输入用户名"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                field="password"
                label="密码"
                rules={[
                  { required: true, message: '请输入密码' },
                  { minLength: 8, message: '密码至少 8 位' },
                ]}
              >
                <Input.Password
                  prefix={<IconLock />}
                  placeholder="请输入密码"
                  size="large"
                />
              </Form.Item>

              <Form.Item style={{ marginBottom: 0, marginTop: 8 }}>
                <Button
                  type="primary"
                  htmlType="submit"
                  long
                  size="large"
                  loading={loginLoading}
                  style={{ backgroundColor: '#10B981', borderColor: '#10B981', borderRadius: 10 }}
                >
                  登录
                </Button>
              </Form.Item>
            </Form>

            <div className="mt-4 text-center">
              <Text type="secondary" style={{ fontSize: 13 }}>
                还没有账号？{' '}
                <span
                  className="cursor-pointer font-medium"
                  style={{ color: '#10B981' }}
                  onClick={() => setActiveTab('register')}
                >
                  立即注册
                </span>
              </Text>
            </div>
          </TabPane>

          {/* Register tab */}
          <TabPane key="register" title="注册">
            <Form
              form={registerForm}
              layout="vertical"
              onSubmit={handleRegister}
              autoComplete="off"
            >
              <Form.Item
                field="username"
                label="用户名"
                rules={[
                  { required: true, message: '请输入用户名' },
                  { minLength: 2, message: '用户名至少 2 个字符' },
                  { maxLength: 32, message: '用户名最多 32 个字符' },
                ]}
              >
                <Input
                  prefix={<IconUser />}
                  placeholder="请输入用户名"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                field="email"
                label="邮箱"
                rules={[
                  { required: true, message: '请输入邮箱' },
                  { type: 'email', message: '请输入有效的邮箱地址' },
                ]}
              >
                <Input
                  prefix={<IconEmail />}
                  placeholder="请输入邮箱"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                field="password"
                label="密码"
                rules={[
                  { required: true, message: '请输入密码' },
                  { minLength: 8, message: '密码至少 8 位' },
                ]}
              >
                <Input.Password
                  prefix={<IconLock />}
                  placeholder="至少 8 位字符"
                  size="large"
                />
              </Form.Item>

              <Form.Item
                field="confirmPassword"
                label="确认密码"
                rules={[{ required: true, message: '请再次输入密码' }]}
              >
                <Input.Password
                  prefix={<IconLock />}
                  placeholder="请再次输入密码"
                  size="large"
                />
              </Form.Item>

              <Form.Item style={{ marginBottom: 0, marginTop: 8 }}>
                <Button
                  type="primary"
                  htmlType="submit"
                  long
                  size="large"
                  loading={registerLoading}
                  style={{ backgroundColor: '#10B981', borderColor: '#10B981', borderRadius: 10 }}
                >
                  注册
                </Button>
              </Form.Item>
            </Form>

            <div className="mt-4 text-center">
              <Text type="secondary" style={{ fontSize: 13 }}>
                已有账号？{' '}
                <span
                  className="cursor-pointer font-medium"
                  style={{ color: '#10B981' }}
                  onClick={() => setActiveTab('login')}
                >
                  立即登录
                </span>
              </Text>
            </div>
          </TabPane>
        </Tabs>
      </div>
    </div>
  )
}
