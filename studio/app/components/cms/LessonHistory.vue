<script setup lang="ts">
import { lineDiff, plainText } from '@ustozjon/content-renderer'
import type { History, Translation } from '~/composables/useCms'

const props = defineProps<{ lessonId: string; current: Translation | null; canEdit: boolean }>()
const emit = defineEmits<{ changed: [] }>()
const { t } = useI18n()
const { date } = useFormat()
const api = useApi()
const history = ref<History | null>(null)
const error = ref<string | null>(null)
const diff = ref<{ label: string; lines: ReturnType<typeof lineDiff> } | null>(null)

async function load() {
  history.value = await api.get<History>(`/studio/cms/lessons/${props.lessonId}/history/`)
}
onMounted(load)
watch(() => props.current?.id, load)

async function act(translationId: string, action: string) {
  error.value = null
  try {
    await api.post(`/studio/cms/translations/${translationId}/${action}/`, {})
    await load()
    emit('changed')
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function restore(versionNo: number) {
  error.value = null
  try {
    await api.post(`/studio/cms/lessons/${props.lessonId}/new-version/`, { restore_from: versionNo, changelog: '' })
    await load()
    emit('changed')
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function compare(tr: Translation) {
  if (!props.current) return
  const old = await api.get<Translation>(`/studio/cms/translations/${tr.id}/`)
  const now = props.current
  diff.value = {
    label: t('history.diffLabel', { from: old.version_no, to: now.version_no, lang: tr.locale.toUpperCase() }),
    lines: lineDiff(`${old.title}\n${plainText(old.body)}`, `${now.title}\n${plainText(now.body)}`),
  }
}
</script>

<template>
  <section class="flex flex-col gap-4" data-testid="lesson-history">
    <ErrorAlert :message-key="error" />
    <p v-if="!history" role="status">{{ t('common.loading') }}</p>
    <template v-else>
      <ol class="flex flex-col gap-3">
        <li v-for="v in history.versions" :key="v.version_no" class="rounded-2xl border border-border bg-surface p-4">
          <div class="flex flex-wrap items-center gap-2">
            <span class="font-bold">{{ t('history.version', { n: v.version_no }) }}</span>
            <span class="text-sm text-ink-muted">{{ date(v.created_at) }} · {{ v.created_by?.email }}</span>
            <span v-if="v.restored_from" class="text-sm text-ink-muted">{{ t('history.restoredFrom', { n: v.restored_from }) }}</span>
            <button v-if="canEdit && v.version_no !== history.versions[0]?.version_no" type="button" class="ml-auto min-h-11 rounded-xl border border-brand px-3 font-bold text-brand" @click="restore(v.version_no)">{{ t('history.restore') }}</button>
          </div>
          <ul class="mt-2 flex flex-col gap-1">
            <li v-for="tr in v.translations" :key="tr.id" class="flex flex-wrap items-center gap-2">
              <span class="font-bold uppercase">{{ tr.locale }}</span>
              <span class="min-w-0 flex-1">{{ tr.title }}</span>
              <StatusBadge :status="tr.status" />
              <button v-if="current && tr.id !== current.id && tr.locale === current.locale" type="button" class="min-h-11 rounded-xl px-3 font-bold text-brand underline" @click="compare(tr)">{{ t('history.compare') }}</button>
              <button v-if="tr.allowed_actions.includes('rollback')" type="button" class="min-h-11 rounded-xl border border-danger px-3 font-bold text-danger" :data-testid="`rollback-${tr.locale}-${v.version_no}`" @click="act(tr.id, 'rollback')">{{ t('history.rollback') }}</button>
            </li>
          </ul>
        </li>
      </ol>
      <section v-if="diff" class="rounded-2xl border border-border bg-surface p-4" aria-live="polite">
        <h3 class="mb-2 font-bold">{{ diff.label }}</h3>
        <pre class="whitespace-pre-wrap font-sans text-sm"><span v-for="(line, i) in diff.lines" :key="i" class="block" :class="line.kind === 'added' ? 'bg-[#E3F5EC]' : line.kind === 'removed' ? 'bg-[#FBE7EA] line-through' : ''">{{ line.kind === 'added' ? '+ ' : line.kind === 'removed' ? '− ' : '  ' }}{{ line.text }}</span></pre>
      </section>
      <section>
        <h3 class="mb-2 font-bold">{{ t('history.journal') }}</h3>
        <ol class="flex flex-col gap-1 text-sm" data-testid="history-journal">
          <li v-for="(e, i) in history.transitions" :key="i" class="flex flex-wrap gap-2 border-b border-border py-1">
            <span class="text-ink-muted">{{ date(e.created_at) }}</span>
            <span class="font-bold">{{ t(`history.action.${e.action}`) }}</span>
            <span v-if="e.locale" class="uppercase">{{ e.locale }}</span>
            <span v-if="e.version_no">{{ t('history.versionShort', { n: e.version_no }) }}</span>
            <span class="text-ink-muted">{{ e.actor?.email }}</span>
            <span v-if="e.comment && e.object_type === 'translation'" class="italic">{{ e.comment }}</span>
          </li>
        </ol>
      </section>
    </template>
  </section>
</template>
