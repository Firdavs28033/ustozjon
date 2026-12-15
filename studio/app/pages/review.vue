<script setup lang="ts">
import type { Translation } from '~/composables/useCms'

definePageMeta({ layout: 'studio' })
const { t } = useI18n()
const { date } = useFormat()
const api = useApi()
const localePath = useLocalePath()
const items = ref<Translation[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    items.value = (await api.get<{ results: Translation[] }>('/studio/cms/review-queue/')).results
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    loading.value = false
  }
})
</script>

<template>
  <section class="flex flex-col gap-4">
    <h1 class="text-2xl font-bold">{{ t('review.title') }}</h1>
    <p class="text-ink-muted">{{ t('review.hint') }}</p>
    <ErrorAlert :message-key="error" />
    <p v-if="loading" role="status">{{ t('common.loading') }}</p>
    <p v-else-if="!items.length" class="rounded-3xl bg-surface p-6 text-ink-muted">{{ t('review.empty') }}</p>
    <ul v-else class="flex flex-col gap-2">
      <li v-for="item in items" :key="item.id" class="flex flex-wrap items-center gap-3 rounded-2xl bg-surface p-4">
        <NuxtLink :to="localePath(`/lessons/${item.lesson_id}`)" class="min-w-0 flex-1 font-bold text-brand underline">{{ item.title }}</NuxtLink>
        <span class="font-bold uppercase">{{ item.locale }}</span>
        <StatusBadge :status="item.status" :outdated="item.outdated" />
        <span class="text-sm text-ink-muted">{{ t('review.author', { email: item.author?.email ?? '' }) }}</span>
        <span class="text-sm text-ink-muted">{{ date(item.updated_at) }}</span>
        <span v-if="item.ai_assisted" class="rounded-full bg-[#FFF3D6] px-2 text-sm font-bold">{{ t('cms.aiAssisted') }}</span>
      </li>
    </ul>
  </section>
</template>
