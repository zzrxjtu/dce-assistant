import { useState, useEffect } from 'react'
import {
  Button,
  Card,
  List,
  Modal,
  Form,
  Input,
  Upload,
  Message,
  Spin,
  Tag,
  Popconfirm,
  Empty,
  Grid,
} from '@arco-design/web-react'
import {
  IconPlus,
  IconUpload,
  IconDelete,
  IconFile,
} from '@arco-design/web-react/icon'
import { knowledgeApi, KnowledgeBase, Document } from '@/api/knowledge'

const { Row, Col } = Grid
const FormItem = Form.Item

export default function Knowledge() {
  const [kbs, setKbs] = useState<KnowledgeBase[]>([])
  const [selectedKb, setSelectedKb] = useState<KnowledgeBase | null>(null)
  const [docs, setDocs] = useState<Document[]>([])
  const [loadingKbs, setLoadingKbs] = useState(false)
  const [loadingDocs, setLoadingDocs] = useState(false)
  const [createModalOpen, setCreateModalOpen] = useState(false)
  const [uploadModalOpen, setUploadModalOpen] = useState(false)
  const [form] = Form.useForm()
  const [creating, setCreating] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [uploadFile, setUploadFile] = useState<File | null>(null)

  useEffect(() => {
    loadKbs()
  }, [])

  useEffect(() => {
    if (selectedKb) loadDocs(selectedKb.id)
  }, [selectedKb])

  async function loadKbs() {
    setLoadingKbs(true)
    try {
      const data = await knowledgeApi.listBases()
      const list = Array.isArray(data) ? data : []
      setKbs(list)
      if (list.length > 0 && !selectedKb) setSelectedKb(list[0])
    } catch {
      Message.error('加载知识库失败')
    } finally {
      setLoadingKbs(false)
    }
  }

  async function loadDocs(kbId: string) {
    setLoadingDocs(true)
    try {
      const data = await knowledgeApi.listDocuments(kbId)
      setDocs(Array.isArray(data) ? data : [])
    } catch {
      Message.error('加载文档失败')
    } finally {
      setLoadingDocs(false)
    }
  }

  async function handleCreateKb() {
    const values = await form.validate()
    setCreating(true)
    try {
      await knowledgeApi.createBase(values)
      Message.success('知识库创建成功')
      setCreateModalOpen(false)
      form.resetFields()
      loadKbs()
    } catch {
      Message.error('创建失败')
    } finally {
      setCreating(false)
    }
  }

  async function handleDeleteKb(id: string) {
    try {
      await knowledgeApi.deleteBase(id)
      Message.success('已删除')
      setKbs((prev) => prev.filter((k) => k.id !== id))
      if (selectedKb?.id === id) setSelectedKb(null)
    } catch {
      Message.error('删除失败')
    }
  }

  async function handleUpload() {
    if (!uploadFile || !selectedKb) return
    setUploading(true)
    try {
      await knowledgeApi.uploadDocument(selectedKb.id, uploadFile)
      Message.success('文档上传成功，正在处理...')
      setUploadModalOpen(false)
      setUploadFile(null)
      loadDocs(selectedKb.id)
    } catch {
      Message.error('上传失败')
    } finally {
      setUploading(false)
    }
  }

  async function handleDeleteDoc(docId: string) {
    try {
      await knowledgeApi.deleteDocument(docId)
      Message.success('文档已删除')
      setDocs((prev) => prev.filter((d) => d.id !== docId))
    } catch {
      Message.error('删除失败')
    }
  }

  const statusColor = (s: string) =>
    s === 'completed' ? 'green' : s === 'processing' ? 'orange' : 'red'

  const statusText = (s: string) =>
    s === 'completed' ? '已完成' : s === 'processing' ? '处理中' : '失败'

  return (
    <div style={{ padding: 24, height: '100%' }}>
      <Row gutter={16} style={{ height: '100%' }}>
        {/* Left: KB list */}
        <Col span={8}>
          <Card
            title="知识库"
            extra={
              <Button
                type="primary"
                icon={<IconPlus />}
                size="small"
                onClick={() => setCreateModalOpen(true)}
              >
                新建
              </Button>
            }
            style={{ height: '100%' }}
          >
            {loadingKbs ? (
              <Spin style={{ display: 'block', margin: '40px auto' }} />
            ) : kbs.length === 0 ? (
              <Empty description="暂无知识库" />
            ) : (
              <List
                dataSource={kbs}
                render={(kb) => (
                  <List.Item
                    key={kb.id}
                    onClick={() => setSelectedKb(kb)}
                    style={{
                      cursor: 'pointer',
                      background:
                        selectedKb?.id === kb.id ? '#f0fdf4' : undefined,
                      borderRadius: 6,
                      padding: '10px 12px',
                      marginBottom: 4,
                    }}
                    actions={[
                      <Popconfirm
                        key="del"
                        title="确认删除该知识库及所有文档？"
                        onOk={() => handleDeleteKb(kb.id)}
                      >
                        <Button
                          type="text"
                          size="mini"
                          icon={<IconDelete />}
                          status="danger"
                          onClick={(e) => e.stopPropagation()}
                        />
                      </Popconfirm>,
                    ]}
                  >
                    <List.Item.Meta
                      title={kb.name}
                      description={kb.description || '暂无描述'}
                    />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>

        {/* Right: Documents */}
        <Col span={16}>
          <Card
            title={selectedKb ? `📚 ${selectedKb.name}` : '请选择知识库'}
            extra={
              selectedKb && (
                <Button
                  type="primary"
                  icon={<IconUpload />}
                  size="small"
                  onClick={() => setUploadModalOpen(true)}
                >
                  上传文档
                </Button>
              )
            }
            style={{ height: '100%' }}
          >
            {!selectedKb ? (
              <Empty description="请从左侧选择知识库" />
            ) : loadingDocs ? (
              <Spin style={{ display: 'block', margin: '40px auto' }} />
            ) : docs.length === 0 ? (
              <Empty description="暂无文档，请上传" />
            ) : (
              <List
                dataSource={docs}
                render={(doc) => (
                  <List.Item
                    key={doc.id}
                    actions={[
                      <Popconfirm
                        key="del"
                        title="确认删除该文档？"
                        onOk={() => handleDeleteDoc(doc.id)}
                      >
                        <Button
                          type="text"
                          size="mini"
                          icon={<IconDelete />}
                          status="danger"
                        />
                      </Popconfirm>,
                    ]}
                  >
                    <List.Item.Meta
                      avatar={
                        <IconFile style={{ fontSize: 24, color: '#10B981' }} />
                      }
                      title={
                        <span>
                          {doc.filename}
                          <Tag
                            color={statusColor(doc.status)}
                            style={{ marginLeft: 8 }}
                          >
                            {statusText(doc.status)}
                          </Tag>
                        </span>
                      }
                      description={`${doc.chunk_count} 个文本块 · ${new Date(doc.created_at).toLocaleDateString()}`}
                    />
                  </List.Item>
                )}
              />
            )}
          </Card>
        </Col>
      </Row>

      {/* Create KB Modal */}
      <Modal
        title="新建知识库"
        visible={createModalOpen}
        onCancel={() => setCreateModalOpen(false)}
        onOk={handleCreateKb}
        confirmLoading={creating}
      >
        <Form form={form} layout="vertical">
          <FormItem
            label="知识库名称"
            field="name"
            rules={[{ required: true, message: '请输入知识库名称' }]}
          >
            <Input placeholder="例如：数据中心标准规范库" />
          </FormItem>
          <FormItem label="描述" field="description">
            <Input.TextArea
              placeholder="描述该知识库的内容和用途"
              rows={3}
            />
          </FormItem>
        </Form>
      </Modal>

      {/* Upload Modal */}
      <Modal
        title="上传文档"
        visible={uploadModalOpen}
        onCancel={() => {
          setUploadModalOpen(false)
          setUploadFile(null)
        }}
        onOk={handleUpload}
        confirmLoading={uploading}
        okText="开始上传"
      >
        <Upload
          drag
          accept=".pdf,.txt,.md"
          limit={1}
          beforeUpload={(file) => {
            setUploadFile(file)
            return false
          }}
          onRemove={() => setUploadFile(null)}
          tip="支持 PDF / TXT / MD 格式，最大 50MB"
        />
      </Modal>
    </div>
  )
}
