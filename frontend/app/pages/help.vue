<script setup lang="ts">
const { t, tm, rt } = useI18n()
const localePath = useLocalePath()
useHead({ title: () => `${t('help.title')} · ${t('common.appName')}` })
interface Qa { q: string; a: string }
const faq = computed(() =>
  (tm('help.faq') as Record<string, unknown>[]).map((item) => ({
    q: rt(item.q as Parameters<typeof rt>[0]),
    a: rt(item.a as Parameters<typeof rt>[0]),
  })) as Qa[],
)
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('help.title') }}</h1>
    <details v-for="(item, i) in faq" :key="i" class="rounded-xl border-2 border-border p-3">
      <summary class="cursor-pointer font-bold">{{ item.q }}</summary>
      <p class="mt-2">{{ item.a }}</p>
    </details>
    <p class="text-ink-muted">{{ t('help.contact') }}</p>
    <NuxtLink :to="localePath('/login')" class="font-bold text-brand underline">{{ t('help.backToLogin') }}</NuxtLink>
  </section>
</template>
