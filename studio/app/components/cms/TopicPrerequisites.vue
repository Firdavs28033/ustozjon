<script setup lang="ts">
import type { Labels, TreeNode } from '~/composables/useCms'

// Authored prerequisites between topics of the same course. Cycles are refused by the API; students are not yet
// gated by them (the learning engine arrives in Phase 3).
const props = defineProps<{ topic: { id: string; prerequisites: { id: string; translations: Labels }[] }; tree: TreeNode[] }>()
const { t, locale } = useI18n()
const api = useApi()
const current = ref(props.topic.prerequisites)
const choice = ref('')
const error = ref<string | null>(null)

const candidates = computed(() => {
  for (const subject of props.tree) {
    for (const course of (subject.children ?? []) as TreeNode[]) {
      const topics = ((course.children ?? []) as TreeNode[]).flatMap((m) => (m.children ?? []).filter((c) => c.kind === 'topic') as TreeNode[])
      if (topics.some((x) => x.id === props.topic.id)) {
        const taken = new Set([props.topic.id, ...current.value.map((p) => p.id)])
        return topics.filter((x) => !taken.has(x.id))
      }
    }
  }
  return []
})

async function add() {
  if (!choice.value) return
  error.value = null
  try {
    const node = await api.post<{ prerequisites: { id: string; translations: Labels }[] }>(`/studio/cms/topics/${props.topic.id}/prerequisites/`, { requires: choice.value })
    current.value = node.prerequisites
    choice.value = ''
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function remove(id: string) {
  error.value = null
  try {
    await api.del(`/studio/cms/topics/${props.topic.id}/prerequisites/${id}/`)
    current.value = current.value.filter((p) => p.id !== id)
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="flex flex-col gap-2 rounded-2xl border border-border p-4">
    <h3 class="font-bold">{{ t('cms.prerequisites.title') }}</h3>
    <p class="text-sm text-ink-muted">{{ t('cms.prerequisites.hint') }}</p>
    <ErrorAlert :message-key="error" />
    <ul v-if="current.length" class="flex flex-wrap gap-2">
      <li v-for="p in current" :key="p.id" class="flex items-center gap-1 rounded-full bg-surface-violet py-1 pl-3 pr-1">
        {{ labelOf(p.translations, locale).text }}
        <button type="button" class="min-h-9 min-w-9 rounded-full hover:bg-surface" :aria-label="t('cms.prerequisites.remove')" @click="remove(p.id)">✕</button>
      </li>
    </ul>
    <div v-if="candidates.length" class="flex flex-col gap-2 sm:flex-row">
      <label for="prereq-select" class="sr-only">{{ t('cms.prerequisites.add') }}</label>
      <select id="prereq-select" v-model="choice" class="min-h-11 flex-1 rounded-xl border-2 border-border-control bg-surface px-3">
        <option value="">{{ t('cms.prerequisites.choose') }}</option>
        <option v-for="c in candidates" :key="c.id" :value="c.id">{{ labelOf(c.translations, locale).text }}</option>
      </select>
      <button type="button" class="min-h-11 rounded-xl border-2 border-brand px-4 font-bold text-brand" :disabled="!choice" @click="add">{{ t('cms.prerequisites.add') }}</button>
    </div>
  </section>
</template>
