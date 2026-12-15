import { defineComponent, h, onMounted, ref, watch } from 'vue'
import { KATEX_OPTIONS } from './schema'

/**
 * Renders LaTeX with KaTeX on the client (trust: false). KaTeX is loaded lazily, so pages without formulas do not
 * pay for it. Server-side and until KaTeX loads, the LaTeX source is shown as escaped text (accessible fallback).
 */
export const MathFormula = defineComponent({
  name: 'MathFormula',
  props: {
    latex: { type: String, required: true },
    display: { type: Boolean, default: false },
  },
  setup(props) {
    const el = ref<HTMLElement | null>(null)
    async function draw() {
      if (!el.value) return
      const [{ default: katex }] = await Promise.all([import('katex'), import('katex/dist/katex.min.css')])
      katex.render(props.latex, el.value, { ...KATEX_OPTIONS, displayMode: props.display })
    }
    onMounted(draw)
    watch(() => [props.latex, props.display], draw)
    return () =>
      h(
        props.display ? 'div' : 'span',
        { ref: el, class: props.display ? 'uz-math uz-math-block' : 'uz-math', 'data-latex': props.latex },
        props.latex,
      )
  },
})
