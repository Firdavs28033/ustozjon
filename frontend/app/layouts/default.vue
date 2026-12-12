<script setup lang="ts">
const { t } = useI18n()
const localePath = useLocalePath()
const { me, logout } = useSession()

async function onLogout() {
  await logout()
  await navigateTo(localePath('/'))
}
</script>

<template>
  <div class="mx-auto flex min-h-screen max-w-3xl flex-col gap-6 p-4">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <NuxtLink :to="localePath('/')" class="text-2xl font-bold text-brand">{{ t('common.appName') }}</NuxtLink>
      <div class="flex items-center gap-3">
        <LanguageSwitcher />
        <button v-if="me" type="button" class="min-h-11 px-3 font-bold text-brand underline" @click="onLogout">
          {{ t('common.logout') }}
        </button>
      </div>
    </header>
    <main class="flex-1">
      <slot />
    </main>
    <footer class="text-base text-ink-muted">{{ t('common.independent') }}</footer>
  </div>
</template>
