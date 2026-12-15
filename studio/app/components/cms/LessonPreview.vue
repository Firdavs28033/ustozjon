<script setup lang="ts">
import { ContentRenderer, type DocNode } from '@ustozjon/content-renderer'

// Student-facing preview: the same renderer and the same lesson styles as the student app.
defineProps<{ title: string; body: DocNode | null | undefined; locale: string }>()
const { t } = useI18n()
const callouts = computed(() => ({ info: t('callout.info'), tip: t('callout.tip'), warning: t('callout.warning') }))
</script>

<template>
  <article class="uz-student-card" :lang="locale" data-testid="lesson-preview">
    <h2 class="mb-3 text-2xl font-bold">{{ title }}</h2>
    <ContentRenderer :doc="body ?? null" :image-url="studioImageUrl" :callout-labels="callouts" />
  </article>
</template>
