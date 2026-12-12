<script setup lang="ts">
// Public privacy summary. DRAFT: replaced by the lawyer-reviewed policy before launch (R-04, CHILD_SAFETY §3).
const { t, tm, rt } = useI18n()
useHead({ title: () => `${t('privacyPolicy.title')} · ${t('common.appName')}` })
const items = computed(() => (tm('privacyPolicy.items') as unknown[]).map((i) => rt(i as Parameters<typeof rt>[0])))
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('privacyPolicy.title') }}</h1>
    <p class="rounded-xl bg-surface-violet p-3 text-base" data-testid="draft-notice">{{ t('privacyPolicy.draft') }}</p>
    <ul class="flex list-disc flex-col gap-2 pl-6">
      <li v-for="(item, i) in items" :key="i">{{ item }}</li>
    </ul>
  </section>
</template>
