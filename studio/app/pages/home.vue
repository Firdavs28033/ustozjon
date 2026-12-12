<script setup lang="ts">
interface Me { roles: string[] }
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const me = ref<Me | null>(null)
const error = ref<string | null>(null)

onMounted(async () => {
  try {
    me.value = await api.get<Me>('/studio/whoami/')
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.mfa_required') await navigateTo(localePath('/mfa'))
  }
})
</script>

<template>
  <section class="flex flex-col gap-3 rounded-2xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('home.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <template v-if="me">
      <p>{{ t('home.welcome') }}</p>
      <p class="text-ink-muted">{{ t('home.roles', { roles: me.roles.join(', ') }) }}</p>
    </template>
  </section>
</template>
