<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()

async function logout() {
  await api.post('/auth/logout/').catch(() => undefined)
  await navigateTo(localePath('/'))
}
</script>

<template>
  <div class="mx-auto flex min-h-screen max-w-5xl flex-col gap-6 p-4">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-3">
      <span class="text-xl font-bold text-brand">{{ t('common.appName') }}</span>
      <div class="flex items-center gap-3">
        <LanguageSwitcher />
        <button type="button" class="min-h-11 px-3 font-bold text-brand underline" @click="logout">{{ t('common.logout') }}</button>
      </div>
    </header>
    <main class="flex-1"><slot /></main>
    <footer class="text-sm text-ink-muted">{{ t('common.independent') }}</footer>
  </div>
</template>
