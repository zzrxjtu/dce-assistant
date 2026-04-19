import { useState, useCallback, useRef } from 'react'
import { parseSSEChunk } from '@/utils'

export interface SSEMessage {
  type: 'thinking' | 'answer' | 'done' | 'error' | string
  content?: string
  data?: unknown
}

interface UseSSEOptions {
  onMessage?: (msg: SSEMessage) => void
  onDone?: () => void
  onError?: (err: Error) => void
}

interface UseSSEReturn {
  isStreaming: boolean
  error: Error | null
  startStream: (response: Response) => Promise<void>
  stopStream: () => void
}

export function useSSE(options: UseSSEOptions = {}): UseSSEReturn {
  const [isStreaming, setIsStreaming] = useState(false)
  const [error, setError] = useState<Error | null>(null)
  const abortRef = useRef<boolean>(false)
  const readerRef = useRef<ReadableStreamDefaultReader<Uint8Array> | null>(null)

  const stopStream = useCallback(() => {
    abortRef.current = true
    if (readerRef.current) {
      readerRef.current.cancel().catch(() => {})
      readerRef.current = null
    }
    setIsStreaming(false)
  }, [])

  const startStream = useCallback(
    async (response: Response) => {
      if (!response.body) {
        const err = new Error('Response body is null')
        setError(err)
        options.onError?.(err)
        return
      }

      abortRef.current = false
      setIsStreaming(true)
      setError(null)

      const reader = response.body.getReader()
      readerRef.current = reader
      const decoder = new TextDecoder('utf-8')
      let buffer = ''

      try {
        while (true) {
          if (abortRef.current) break

          const { done, value } = await reader.read()
          if (done) break

          buffer += decoder.decode(value, { stream: true })

          // Process complete SSE events (separated by double newlines)
          const parts = buffer.split('\n\n')
          // Keep the last incomplete part in the buffer
          buffer = parts.pop() ?? ''

          for (const part of parts) {
            if (!part.trim()) continue
            const parsed = parseSSEChunk(part + '\n\n')
            for (const item of parsed) {
              const msg = item as SSEMessage
              if (msg.type === 'done') {
                options.onDone?.()
                return
              }
              options.onMessage?.(msg)
            }
          }
        }

        // Process any remaining buffer
        if (buffer.trim()) {
          const parsed = parseSSEChunk(buffer)
          for (const item of parsed) {
            const msg = item as SSEMessage
            if (msg.type !== 'done') {
              options.onMessage?.(msg)
            }
          }
        }

        options.onDone?.()
      } catch (err) {
        if (abortRef.current) return // User stopped manually
        const error = err instanceof Error ? err : new Error(String(err))
        setError(error)
        options.onError?.(error)
      } finally {
        readerRef.current = null
        setIsStreaming(false)
      }
    },
    [options]
  )

  return { isStreaming, error, startStream, stopStream }
}
