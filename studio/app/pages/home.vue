<script setup lang="ts">
import type { LessonSummary, Translation, TreeNode } from '~/composables/useCms'

// Studio dashboard: real counts from the content tree and the review queue. No sample numbers (design package
// shared requirements: keep sample data out of production defaults).
definePageMeta({ layout: 'studio' })
interface Me { email: string; roles: string[] }
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const me = ref<Me | null>(null)
const tree = ref<TreeNode[]>([])
const queue = ref<Translation[]>([])
const error = ref<string | null>(null)

function walk(nodes: (TreeNode | LessonSummary)[], visit: (n: TreeNode | LessonSummary) => void) {
  for (const n of nodes) {
    visit(n)
    if (n.kind !== 'lesson') walk(n.children ?? [], visit)
  }
}

const stats = computed(() => {
  const s = { courses: 0, topics: 0, lessons: 0, live: 0 }
  walk(tree.value, (n) => {
    if (n.kind === 'course') s.courses++
    if (n.kind === 'topic') s.topics++
    if (n.kind === 'lesson' && !n.archived) {
      s.lessons++
      if (n.locales.uz.live || n.locales.ru.live) s.live++
    }
  })
  return s
})

onMounted(async () => {
  try {
    me.value = await api.get<Me>('/studio/whoami/')
    const [treeData, queueData] = await Promise.all([
      api.get<{ results: TreeNode[] }>('/studio/cms/tree/'),
      api.get<{ results: Translation[] }>('/studio/cms/review-queue/'),
    ])
    tree.value = treeData.results
    queue.value = queueData.results
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.mfa_required') await navigateTo(localePath('/mfa'))
  }
})
</script>

<template>
  <section class="flex flex-col gap-6">
    <div>
      <h1 class="text-2xl font-bold">{{ t('home.title') }}</h1>
      <p class="text-ink-muted">{{ t('home.welcome') }}</p>
      <p v-if="me" class="text-sm text-ink-muted">{{ t('home.roles', { roles: me.roles.map((r) => t(`roles.${r}`)).join(', ') }) }}</p>
    </div>
    <ErrorAlert :message-key="error" />
    <ul class="grid grid-cols-2 gap-3 md:grid-cols-4" :aria-label="t('home.statsLabel')">
      <li v-for="(value, key) in stats" :key="key" class="rounded-3xl bg-surface p-4 shadow-sm" :data-testid="`stat-${key}`">
        <p class="text-sm font-bold text-ink-muted">{{ t(`home.stats.${key}`) }}</p>
        <p class="text-3xl font-bold text-brand">{{ value }}</p>
      </li>
    </ul>
    <div class="grid gap-6 lg:grid-cols-2">
      <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5 shadow-sm">
        <h2 class="text-lg font-bold">{{ t('home.quick') }}</h2>
        <NuxtLink :to="localePath('/content')" class="flex min-h-12 items-center rounded-2xl bg-surface-violet px-4 font-bold text-brand" data-testid="quick-content">{{ t('home.openContent') }}</NuxtLink>
        <NuxtLink :to="localePath('/review')" class="flex min-h-12 items-center rounded-2xl bg-surface-sky px-4 font-bold text-ink">{{ t('home.openReview') }}</NuxtLink>
        <p class="text-sm text-ink-muted">{{ t('home.laterFeatures') }}</p>
      </section>
      <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5 shadow-sm">
        <h2 class="text-lg font-bold">{{ t('home.tasks') }}</h2>
        <p v-if="!queue.length" class="text-ink-muted">{{ t('home.noTasks') }}</p>
        <ul v-else class="flex flex-col gap-2">
          <li v-for="item in queue.slice(0, 6)" :key="item.id" class="flex flex-wrap items-center gap-2">
            <NuxtLink :to="localePath(`/lessons/${item.lesson_id}`)" class="font-bold text-brand underline">{{ item.title }}</NuxtLink>
            <span class="text-sm uppercase">{{ item.locale }}</span>
            <StatusBadge :status="item.status" />
          </li>
        </ul>
      </section>
    </div>
  </section>
</template>
