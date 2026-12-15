/**
 * TipTap configuration matching the server-side lesson schema (backend cms/richtext.py, ADR-0011).
 * Links, code blocks and raw HTML are not available. Images are referenced by uploaded asset id only.
 */
import { Extension, Node, mergeAttributes, type Extensions } from '@tiptap/core'
import StarterKit from '@tiptap/starter-kit'
import { VueNodeViewRenderer } from '@tiptap/vue-3'
import ImageView from './ImageView.vue'
import MathView from './MathView.vue'

declare module '@tiptap/core' {
  interface Commands<ReturnType> {
    ustozjon: {
      insertMath: (latex: string, display: boolean) => ReturnType
      insertLessonImage: (asset: string, alt: string) => ReturnType
      toggleCallout: (variant: 'info' | 'tip' | 'warning') => ReturnType
    }
  }
}

export const MathInline = Node.create({
  name: 'mathInline',
  group: 'inline',
  inline: true,
  atom: true,
  selectable: true,
  addAttributes: () => ({ latex: { default: '' } }),
  parseHTML: () => [{ tag: 'span[data-math-inline]', getAttrs: (el) => ({ latex: (el as HTMLElement).dataset.latex ?? '' }) }],
  renderHTML: ({ node }) => ['span', { 'data-math-inline': '', 'data-latex': node.attrs.latex }, node.attrs.latex],
  addNodeView: () => VueNodeViewRenderer(MathView),
})

export const MathBlock = Node.create({
  name: 'mathBlock',
  group: 'block',
  atom: true,
  selectable: true,
  addAttributes: () => ({ latex: { default: '' } }),
  parseHTML: () => [{ tag: 'div[data-math-block]', getAttrs: (el) => ({ latex: (el as HTMLElement).dataset.latex ?? '' }) }],
  renderHTML: ({ node }) => ['div', { 'data-math-block': '', 'data-latex': node.attrs.latex }, node.attrs.latex],
  addNodeView: () => VueNodeViewRenderer(MathView),
})

export const LessonImage = Node.create({
  name: 'image',
  group: 'block',
  atom: true,
  selectable: true,
  draggable: true,
  addAttributes: () => ({ asset: { default: null }, alt: { default: '' } }),
  // Pasted HTML images are not accepted: an image must be uploaded and re-encoded by the server first.
  parseHTML: () => [],
  renderHTML: ({ node }) => ['figure', { 'data-asset': node.attrs.asset }],
  addNodeView: () => VueNodeViewRenderer(ImageView),
})

export const Callout = Node.create({
  name: 'callout',
  group: 'block',
  content: '(paragraph|heading|bulletList|orderedList|mathBlock|image)+',
  defining: true,
  addAttributes: () => ({ variant: { default: 'info' } }),
  parseHTML: () => [{ tag: 'aside[data-callout]', getAttrs: (el) => ({ variant: (el as HTMLElement).dataset.callout ?? 'info' }) }],
  renderHTML: ({ node, HTMLAttributes }) =>
    ['aside', mergeAttributes(HTMLAttributes, { 'data-callout': node.attrs.variant, class: `uz-callout uz-callout-${node.attrs.variant}` }), 0],
})

const Commands = Extension.create({
  name: 'ustozjonCommands',
  addCommands() {
    return {
      insertMath:
        (latex, display) =>
        ({ commands }) =>
          // A block is followed by an empty paragraph so the cursor leaves the atom and the next insert does not
          // replace it.
          display
            ? commands.insertContent([{ type: 'mathBlock', attrs: { latex } }, { type: 'paragraph' }])
            : commands.insertContent({ type: 'mathInline', attrs: { latex } }),
      insertLessonImage:
        (asset, alt) =>
        ({ commands }) =>
          commands.insertContent([{ type: 'image', attrs: { asset, alt } }, { type: 'paragraph' }]),
      toggleCallout:
        (variant) =>
        ({ commands, editor }) =>
          editor.isActive('callout') ? commands.lift('callout') : commands.wrapIn('callout', { variant }),
    }
  },
})

export function lessonExtensions(): Extensions {
  return [
    StarterKit.configure({
      heading: { levels: [2, 3] },
      link: false,
      codeBlock: false,
    }),
    MathInline,
    MathBlock,
    LessonImage,
    Callout,
    Commands,
  ]
}
