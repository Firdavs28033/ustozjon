/**
 * Lesson body document types (ADR-0011). The server validates documents (backend cms/richtext.py); the renderer
 * still treats every document as untrusted and renders only the node types and attributes listed here.
 */
export interface DocNode {
  type: string
  attrs?: Record<string, unknown>
  content?: DocNode[]
  text?: string
  marks?: { type: string }[]
}

export const MARK_TAGS: Record<string, string> = {
  bold: 'strong',
  italic: 'em',
  underline: 'u',
  strike: 's',
  code: 'code',
}

export const KATEX_OPTIONS = {
  throwOnError: false,
  trust: false, // no \href, \url, \includegraphics, \html* (SECURITY T4)
  strict: 'ignore' as const,
  maxSize: 10,
  maxExpand: 200,
  output: 'htmlAndMathml' as const,
}

export const CALLOUT_VARIANTS = ['info', 'tip', 'warning'] as const

/** Plain text of a document (for diffs and empty checks). */
export function plainText(node: DocNode | null | undefined): string {
  if (!node || typeof node !== 'object') return ''
  if (node.type === 'text') return typeof node.text === 'string' ? node.text : ''
  if (node.type === 'mathInline' || node.type === 'mathBlock') return String(node.attrs?.latex ?? '')
  const inner = (node.content ?? []).map(plainText).join('')
  const block = ['paragraph', 'heading', 'listItem', 'mathBlock', 'blockquote', 'callout'].includes(node.type)
  return block ? `${inner}\n` : inner
}
