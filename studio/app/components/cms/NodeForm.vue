<script setup lang="ts">
import type { Labels, Locale, NodeKind } from '~/composables/useCms'

// Create or edit a structure node (subject, course, module, topic) with Uzbek and Russian labels.
const props = defineProps<{
  kind: NodeKind
  parentId?: string | null
  node?: { id: string; translations: Labels; code?: string; is_exam_subject?: boolean; exam_spec_ref?: string; target_grade?: number | null } | null
}>()
const emit = defineEmits<{ saved: [id: string]; close: [] }>()
const { t } = useI18n()
const api = useApi()

const fields = reactive<Record<Locale, { title: string; description: string }>>({
  uz: { title: props.node?.translations.uz?.title ?? '', description: props.node?.translations.uz?.description ?? '' },
  ru: { title: props.node?.translations.ru?.title ?? '', description: props.node?.translations.ru?.description ?? '' },
})
const code = ref(props.node?.code ?? '')
const isExam = ref(props.node?.is_exam_subject ?? false)
const examRef = ref(props.node?.exam_spec_ref ?? '')
const grade = ref(props.node?.target_grade ? String(props.node.target_grade) : '')
const error = ref<string | null>(null)
const busy = ref(false)

async function save() {
  error.value = null
  busy.value = true
  const translations: Record<string, { title: string; description: string } | null> = {}
  for (const locale of LOCALES) {
    const f = fields[locale]
    translations[locale] = f.title.trim() || f.description.trim() ? { title: f.title.trim(), description: f.description.trim() } : null
  }
  const body: Record<string, unknown> = { translations }
  if (props.kind === 'subject') Object.assign(body, { is_exam_subject: isExam.value, exam_spec_ref: examRef.value })
  if (props.kind === 'course') body.target_grade = grade.value ? Number(grade.value) : null
  try {
    let id: string
    if (props.node) {
      id = (await api.patch<{ id: string }>(`/studio/cms/${props.kind}s/${props.node.id}/`, body)).id
    } else {
      if (props.kind === 'subject') body.code = code.value.trim()
      else body.parent = props.parentId
      id = (await api.post<{ id: string }>(`/studio/cms/${props.kind}s/`, body)).id
    }
    emit('saved', id)
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <ModalDialog :title="t(node ? `cms.edit.${kind}` : `cms.create.${kind}`)" @close="emit('close')">
    <form class="flex flex-col gap-4" data-testid="node-form" @submit.prevent="save">
      <ErrorAlert :message-key="error" />
      <fieldset v-for="locale in LOCALES" :key="locale" class="flex flex-col gap-3 rounded-2xl border border-border p-4">
        <legend class="px-1 font-bold">{{ t(`lang.${locale}`) }}</legend>
        <UiField :id="`node-title-${locale}`" v-model="fields[locale].title" :label="t('cms.form.title')" :maxlength="200" />
        <div class="flex flex-col gap-1">
          <label :for="`node-desc-${locale}`" class="font-bold">{{ t('cms.form.description') }}</label>
          <textarea :id="`node-desc-${locale}`" v-model="fields[locale].description" rows="2" maxlength="2000" class="rounded-xl border-2 border-border-control bg-surface px-4 py-2 hover:border-border-control-hover" />
        </div>
      </fieldset>
      <p class="text-sm text-ink-muted">{{ t('cms.form.oneLanguageHint') }}</p>
      <template v-if="kind === 'subject'">
        <UiField v-if="!node" id="node-code" v-model="code" :label="t('cms.form.code')" :hint="t('cms.form.codeHint')" :maxlength="64" required />
        <label class="flex min-h-11 items-center gap-2 font-bold">
          <input v-model="isExam" type="checkbox" class="size-5 accent-brand">
          {{ t('cms.form.examSubject') }}
        </label>
        <UiField id="node-exam-ref" v-model="examRef" :label="t('cms.form.examRef')" :hint="t('cms.form.examRefHint')" :maxlength="300" />
      </template>
      <UiField v-if="kind === 'course'" id="node-grade" v-model="grade" :label="t('cms.form.grade')" inputmode="numeric" :maxlength="2" />
      <slot />
      <div class="flex flex-col gap-2 sm:flex-row">
        <UiButton type="submit" :disabled="busy" data-testid="node-save">{{ t('cms.actions.save') }}</UiButton>
        <UiButton variant="secondary" @click="emit('close')">{{ t('common.cancel') }}</UiButton>
      </div>
    </form>
  </ModalDialog>
</template>
