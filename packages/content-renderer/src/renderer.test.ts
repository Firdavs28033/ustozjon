import { describe, expect, it } from 'vitest'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { ContentRenderer, lineDiff, plainText, type DocNode } from './index'

async function html(doc: unknown): Promise<string> {
  const app = createSSRApp({
    render: () => h(ContentRenderer, { doc: doc as DocNode, imageUrl: (id: string) => `/api/v1/learn/media/${id}/` }),
  })
  return renderToString(app)
}

const ASSET = '01936b3e-0000-7000-8000-000000000000'

describe('ContentRenderer', () => {
  it('renders the supported schema', async () => {
    const out = await html({
      type: 'doc',
      content: [
        { type: 'heading', attrs: { level: 2 }, content: [{ type: 'text', text: 'Kasrlar' }] },
        { type: 'paragraph', content: [{ type: 'text', text: 'qalin', marks: [{ type: 'bold' }] }, { type: 'mathInline', attrs: { latex: '\\frac{1}{2}' } }] },
        { type: 'orderedList', attrs: { start: 3 }, content: [{ type: 'listItem', content: [{ type: 'paragraph' }] }] },
        { type: 'callout', attrs: { variant: 'tip' }, content: [{ type: 'paragraph', content: [{ type: 'text', text: 'x' }] }] },
        { type: 'image', attrs: { asset: ASSET, alt: 'rasm' } },
      ],
    })
    expect(out).toContain('<h2>Kasrlar</h2>')
    expect(out).toContain('<strong>qalin</strong>')
    expect(out).toContain('<ol start="3">')
    expect(out).toContain('uz-callout-tip')
    expect(out).toContain(`src="/api/v1/learn/media/${ASSET}/"`)
    expect(out).toContain('alt="rasm"')
    expect(out).toContain('data-latex="\\frac{1}{2}"')
  })

  const corpus: [string, unknown][] = [
    ['script in text', { type: 'doc', content: [{ type: 'paragraph', content: [{ type: 'text', text: '<script>alert(1)</script><img src=x onerror=alert(1)>' }] }] }],
    ['html node', { type: 'doc', content: [{ type: 'html', text: '<script>alert(1)</script>' }] }],
    ['iframe node', { type: 'doc', content: [{ type: 'iframe', attrs: { src: 'javascript:alert(1)' } }] }],
    ['link mark', { type: 'doc', content: [{ type: 'paragraph', content: [{ type: 'text', text: 'x', marks: [{ type: 'link', attrs: { href: 'javascript:alert(1)' } }] }] }] }],
    ['onclick attr', { type: 'doc', content: [{ type: 'paragraph', attrs: { onclick: 'alert(1)', style: 'x' }, content: [] }] }],
    ['image by url', { type: 'doc', content: [{ type: 'image', attrs: { src: 'javascript:alert(1)', asset: 'javascript:alert(1)' } }] }],
    ['alt injection', { type: 'doc', content: [{ type: 'image', attrs: { asset: ASSET, alt: '"><script>alert(1)</script>' } }] }],
    ['latex href', { type: 'doc', content: [{ type: 'paragraph', content: [{ type: 'mathInline', attrs: { latex: '\\href{javascript:alert(1)}{x}"><script>' } }] }] }],
    ['heading level injection', { type: 'doc', content: [{ type: 'heading', attrs: { level: 'script' }, content: [] }] }],
    ['callout class injection', { type: 'doc', content: [{ type: 'callout', attrs: { variant: '" onmouseover="alert(1)' }, content: [] }] }],
    ['ordered start injection', { type: 'doc', content: [{ type: 'orderedList', attrs: { start: '1" onclick="x' }, content: [] }] }],
    ['not an object', '<p onclick=alert(1)>x</p>'],
  ]

  for (const [name, doc] of corpus) {
    it(`neutralizes: ${name}`, async () => {
      const out = await html(doc)
      expect(out).not.toMatch(/<script/i)
      expect(out).not.toMatch(/<[^>]*\son[a-z]+=/i)
      expect(out).not.toMatch(/(href|src)="javascript:/i)
      expect(out).not.toMatch(/<iframe|<a\s|style=/i)
    })
  }
})

describe('helpers', () => {
  it('extracts plain text with formulas', () => {
    expect(plainText({ type: 'doc', content: [{ type: 'paragraph', content: [{ type: 'text', text: 'a' }, { type: 'mathInline', attrs: { latex: 'x^2' } }] }] })).toBe('ax^2\n')
  })
  it('diffs lines', () => {
    expect(lineDiff('a\nb\nc', 'a\nc\nd')).toEqual([
      { kind: 'same', text: 'a' },
      { kind: 'removed', text: 'b' },
      { kind: 'same', text: 'c' },
      { kind: 'added', text: 'd' },
    ])
  })
})
