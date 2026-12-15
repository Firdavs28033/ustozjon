import { defineComponent, h, type PropType, type VNode } from 'vue'
import { MathFormula } from './MathFormula'
import { CALLOUT_VARIANTS, MARK_TAGS, type DocNode } from './schema'

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i

/**
 * Whitelist renderer for lesson documents. No HTML strings are ever parsed or injected: every element is created
 * with Vue's h(), text is passed as text (escaped), and unknown nodes, marks or attributes are dropped.
 * Images are loaded only by asset id through `imageUrl` (an authorized API endpoint), never from a document URL.
 */
export const ContentRenderer = defineComponent({
  name: 'ContentRenderer',
  props: {
    doc: { type: Object as PropType<DocNode | null>, default: null },
    imageUrl: { type: Function as PropType<(assetId: string) => string>, required: true },
    calloutLabels: { type: Object as PropType<Partial<Record<string, string>>>, default: () => ({}) },
  },
  setup(props) {
    function children(node: DocNode): (VNode | string)[] {
      return Array.isArray(node.content) ? node.content.map(render).filter((c): c is VNode | string => c !== null) : []
    }

    function text(node: DocNode): VNode | string | null {
      if (typeof node.text !== 'string') return null
      let out: VNode | string = node.text
      for (const mark of Array.isArray(node.marks) ? node.marks : []) {
        const tag = mark && typeof mark.type === 'string' ? MARK_TAGS[mark.type] : undefined
        if (tag) out = h(tag, null, [out])
      }
      return out
    }

    function render(node: DocNode): VNode | string | null {
      if (!node || typeof node !== 'object' || typeof node.type !== 'string') return null
      switch (node.type) {
        case 'doc':
          return h('div', { class: 'uz-doc' }, children(node))
        case 'paragraph':
          return h('p', null, children(node))
        case 'heading':
          return h(node.attrs?.level === 3 ? 'h3' : 'h2', null, children(node))
        case 'bulletList':
          return h('ul', null, children(node))
        case 'orderedList': {
          const start = Number(node.attrs?.start)
          return h('ol', Number.isInteger(start) && start > 1 && start < 1000 ? { start } : null, children(node))
        }
        case 'listItem':
          return h('li', null, children(node))
        case 'blockquote':
          return h('blockquote', null, children(node))
        case 'callout': {
          const variant = CALLOUT_VARIANTS.find((v) => v === node.attrs?.variant) ?? 'info'
          const label = props.calloutLabels[variant]
          return h('aside', { class: `uz-callout uz-callout-${variant}`, role: 'note', 'aria-label': label }, children(node))
        }
        case 'horizontalRule':
          return h('hr')
        case 'hardBreak':
          return h('br')
        case 'text':
          return text(node)
        case 'mathInline':
        case 'mathBlock': {
          const latex = node.attrs?.latex
          if (typeof latex !== 'string' || !latex) return null
          return h(MathFormula, { latex, display: node.type === 'mathBlock' })
        }
        case 'image': {
          const asset = node.attrs?.asset
          if (typeof asset !== 'string' || !UUID.test(asset)) return null
          const alt = typeof node.attrs?.alt === 'string' ? node.attrs.alt : ''
          return h('figure', { class: 'uz-figure' }, [
            h('img', { src: props.imageUrl(asset), alt, loading: 'lazy', decoding: 'async' }),
          ])
        }
        default:
          return null
      }
    }

    return () => (props.doc ? render(props.doc) : null)
  },
})
