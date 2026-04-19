import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import type { Components } from 'react-markdown'

interface MarkdownRendererProps {
  content: string
  className?: string
}

const components: Components = {
  pre({ children, ...props }) {
    return (
      <pre {...props}>
        {children}
      </pre>
    )
  },

  code({ className, children, node, ...props }) {
    const isBlock = node?.position &&
      node.position.start.line !== node.position.end.line ||
      className?.includes('language-') ||
      className?.includes('hljs')

    if (isBlock) {
      const match = /language-(\w+)/.exec(className || '')
      return (
        <div className="relative group">
          {match && (
            <div className="absolute top-2 right-3 text-xs text-slate-400 font-mono select-none">
              {match[1]}
            </div>
          )}
          <code className={className} {...props}>
            {children}
          </code>
        </div>
      )
    }
    return (
      <code className={className} {...props}>
        {children}
      </code>
    )
  },

  a({ href, children, ...props }) {
    const isExternal = href?.startsWith('http')
    return (
      <a
        href={href}
        target={isExternal ? '_blank' : undefined}
        rel={isExternal ? 'noopener noreferrer' : undefined}
        {...props}
      >
        {children}
      </a>
    )
  },

  table({ children, ...props }) {
    return (
      <div className="overflow-x-auto my-4">
        <table {...props}>{children}</table>
      </div>
    )
  },
}

export default function MarkdownRenderer({
  content,
  className = '',
}: MarkdownRendererProps) {
  return (
    <div className={`markdown-body ${className}`}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        rehypePlugins={[rehypeHighlight]}
        components={components}
      >
        {content}
      </ReactMarkdown>
    </div>
  )
}
