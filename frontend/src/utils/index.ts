import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
// eslint-disable-next-line @typescript-eslint/no-require-imports
// dayjs locale is loaded as a side-effect import
import 'dayjs/locale/zh-cn'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

/**
 * Generate a short random ID
 */
export function generateId(): string {
  return Math.random().toString(36).slice(2, 10) + Date.now().toString(36)
}

/**
 * Merge class names, filtering out falsy values.
 */
export function classNames(
  ...classes: (string | undefined | null | false | 0)[]
): string {
  return classes.filter(Boolean).join(' ')
}

/**
 * Format a date string to a human-readable Chinese relative time or formatted date.
 * - If within 24 hours: relative (e.g., "2小时前")
 * - Otherwise: "MM-DD HH:mm"
 */
export function formatDate(dateStr: string | Date): string {
  const d = dayjs(dateStr)
  const diffHours = dayjs().diff(d, 'hour')
  if (diffHours < 24) {
    return d.fromNow()
  }
  if (dayjs().year() === d.year()) {
    return d.format('MM-DD HH:mm')
  }
  return d.format('YYYY-MM-DD')
}

/**
 * Truncate text to maxLength, appending '...' if truncated.
 */
export function truncate(text: string, maxLength = 40): string {
  if (text.length <= maxLength) return text
  return text.slice(0, maxLength) + '...'
}

/**
 * Parse SSE (Server-Sent Events) lines from a chunk of text.
 * Returns an array of parsed data objects.
 */
export function parseSSEChunk(chunk: string): unknown[] {
  const results: unknown[] = []
  const lines = chunk.split('\n')
  for (const line of lines) {
    const trimmed = line.trim()
    if (trimmed.startsWith('data: ')) {
      const dataStr = trimmed.slice(6).trim()
      if (dataStr === '[DONE]') {
        results.push({ type: 'done' })
        continue
      }
      try {
        results.push(JSON.parse(dataStr))
      } catch {
        // ignore malformed JSON
      }
    }
  }
  return results
}

/**
 * Sleep for a given number of milliseconds.
 */
export function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms))
}
