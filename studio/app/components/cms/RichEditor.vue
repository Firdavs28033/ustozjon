<script setup lang="ts">
import { EditorContent, useEditor } from '@tiptap/vue-3'
import type { DocNode } from '@ustozjon/content-renderer'
import { lessonExtensions } from '~/editor/extensions'

// Structured lesson editor (TipTap/ProseMirror JSON, ADR-0011). Produces only nodes the server accepts.
const props = defineProps<{ modelValue: DocNode; editable: boolean; label: string }>()
const emit = defineEmits<{ 'update:modelValue': [doc: DocNode] }>()
const { t } = useI18n()
const api = useApi()

const editor = useEditor({
  content: props.modelValue as object,
  editable: props.editable,
  extensions: lessonExtensions(),
  editorProps: { attributes: { class: 'uz-doc uz-editor', 'aria-label': props.label, 'aria-multiline': 'true', role: 'textbox' } },
  onUpdate: ({ editor: e }) => emit('update:modelValue', e.getJSON() as DocNode),
  onSelectionUpdate: ({ editor: e }) => {
    const latex = e.isActive('mathInline') ? e.getAttributes('mathInline').latex : e.isActive('mathBlock') ? e.getAttributes('mathBlock').latex : null
    if (latex !== null) {
      formula.value = latex
      formulaOpen.value = true
    }
  },
})

watch(() => props.editable, (value) => editor.value?.setEditable(value))
watch(
  () => props.modelValue,
  (doc) => {
    if (editor.value && JSON.stringify(editor.value.getJSON()) !== JSON.stringify(doc)) editor.value.commands.setContent(doc as object, { emitUpdate: false })
  },
)
onBeforeUnmount(() => editor.value?.destroy())

const formulaOpen = ref(false)
const formula = ref('')
const imageOpen = ref(false)
const imageAlt = ref('')
const imageFile = ref<File | null>(null)
const uploadError = ref<string | null>(null)
const uploading = ref(false)

function run(fn: (chain: ReturnType<NonNullable<typeof editor.value>['chain']>) => { run: () => boolean }) {
  if (editor.value) fn(editor.value.chain().focus()).run()
}

function applyFormula(display: boolean) {
  const latex = formula.value.trim()
  if (!latex || !editor.value) return
  const type = editor.value.isActive('mathInline') ? 'mathInline' : editor.value.isActive('mathBlock') ? 'mathBlock' : null
  if (type) editor.value.chain().focus().updateAttributes(type, { latex }).run()
  else editor.value.chain().focus().insertMath(latex, display).run()
  formula.value = ''
  formulaOpen.value = false
}

async function uploadImage() {
  if (!imageFile.value || !editor.value) return
  uploading.value = true
  uploadError.value = null
  try {
    const form = new FormData()
    form.append('file', imageFile.value)
    const asset = await api.upload<{ id: string }>('/studio/cms/media/', form)
    editor.value.chain().focus().insertLessonImage(asset.id, imageAlt.value.trim()).run()
    imageOpen.value = false
    imageAlt.value = ''
    imageFile.value = null
  } catch (e) {
    uploadError.value = problemMessageKey(e)
  } finally {
    uploading.value = false
  }
}

type Active = string | [string, Record<string, unknown>] | null
const buttons = computed((): { key: string; active: Active; run: () => void }[] => [
  { key: 'bold', active: 'bold', run: () => run((c) => c.toggleBold()) },
  { key: 'italic', active: 'italic', run: () => run((c) => c.toggleItalic()) },
  { key: 'underline', active: 'underline', run: () => run((c) => c.toggleUnderline()) },
  { key: 'strike', active: 'strike', run: () => run((c) => c.toggleStrike()) },
  { key: 'h2', active: ['heading', { level: 2 }], run: () => run((c) => c.toggleHeading({ level: 2 })) },
  { key: 'h3', active: ['heading', { level: 3 }], run: () => run((c) => c.toggleHeading({ level: 3 })) },
  { key: 'bulletList', active: 'bulletList', run: () => run((c) => c.toggleBulletList()) },
  { key: 'orderedList', active: 'orderedList', run: () => run((c) => c.toggleOrderedList()) },
  { key: 'blockquote', active: 'blockquote', run: () => run((c) => c.toggleBlockquote()) },
  { key: 'callout', active: 'callout', run: () => run((c) => c.toggleCallout('tip')) },
  { key: 'hr', active: null, run: () => run((c) => c.setHorizontalRule()) },
  { key: 'undo', active: null, run: () => run((c) => c.undo()) },
  { key: 'redo', active: null, run: () => run((c) => c.redo()) },
])

function isActive(active: Active): boolean {
  if (!active || !editor.value) return false
  return Array.isArray(active) ? editor.value.isActive(active[0], active[1]) : editor.value.isActive(active)
}
</script>

<template>
  <div class="flex flex-col rounded-2xl border-2 border-border-control bg-surface focus-within:border-brand">
    <div v-if="editable" class="flex flex-wrap gap-1 border-b border-border p-2" role="toolbar" :aria-label="t('editor.toolbar')">
      <button
        v-for="b in buttons"
        :key="b.key"
        type="button"
        class="editor-btn"
        :class="{ 'is-active': isActive(b.active) }"
        :aria-pressed="b.active ? isActive(b.active) : undefined"
        :title="t(`editor.${b.key}`)"
        @click="b.run"
      >
        {{ t(`editor.short.${b.key}`) }}
      </button>
      <button type="button" class="editor-btn" :aria-expanded="formulaOpen" data-testid="editor-formula" @click="formulaOpen = !formulaOpen">{{ t('editor.formula') }}</button>
      <button type="button" class="editor-btn" :aria-expanded="imageOpen" @click="imageOpen = !imageOpen">{{ t('editor.image') }}</button>
    </div>
    <div v-if="editable && formulaOpen" class="flex flex-col gap-2 border-b border-border bg-canvas p-3">
      <label for="formula-input" class="font-bold">{{ t('editor.latex') }}</label>
      <input id="formula-input" v-model="formula" class="min-h-11 rounded-xl border-2 border-border-control bg-surface px-3 font-mono" :placeholder="t('editor.latexPlaceholder')" data-testid="formula-input" @keydown.enter.prevent="applyFormula(false)">
      <div v-if="formula.trim()" class="rounded-xl bg-surface p-2" aria-live="polite">
        <MathFormula :latex="formula" :display="true" />
      </div>
      <div class="flex flex-wrap gap-2">
        <button type="button" class="editor-btn" data-testid="formula-inline" @click="applyFormula(false)">{{ t('editor.insertInline') }}</button>
        <button type="button" class="editor-btn" data-testid="formula-block" @click="applyFormula(true)">{{ t('editor.insertBlock') }}</button>
      </div>
      <p class="text-sm text-ink-muted">{{ t('editor.latexHint') }}</p>
    </div>
    <div v-if="editable && imageOpen" class="flex flex-col gap-2 border-b border-border bg-canvas p-3">
      <ErrorAlert :message-key="uploadError" />
      <label for="image-file" class="font-bold">{{ t('editor.imageFile') }}</label>
      <input id="image-file" type="file" accept="image/png,image/jpeg,image/webp" class="min-h-11" @change="imageFile = ($event.target as HTMLInputElement).files?.[0] ?? null">
      <UiField id="image-alt" v-model="imageAlt" :label="t('editor.imageAlt')" :hint="t('editor.imageAltHint')" :maxlength="300" />
      <button type="button" class="editor-btn self-start" :disabled="!imageFile || uploading" @click="uploadImage">{{ t('editor.upload') }}</button>
    </div>
    <EditorContent :editor="editor" class="min-h-64 p-4" data-testid="rich-editor" />
  </div>
</template>

<style scoped>
.editor-btn {
  min-height: 2.75rem;
  min-width: 2.75rem;
  border-radius: 0.75rem;
  padding: 0 0.75rem;
  font-weight: 700;
  color: var(--uz-color-ink);
  border: 1px solid var(--uz-color-border);
  background: var(--uz-color-surface);
}
.editor-btn:hover:not(:disabled),
.editor-btn.is-active {
  background: var(--uz-color-surface-violet);
  color: var(--uz-color-brand);
  border-color: var(--uz-color-brand);
}
.editor-btn:disabled {
  opacity: 0.5;
}
</style>
