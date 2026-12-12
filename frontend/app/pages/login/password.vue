<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const { refresh } = useSession()
const localePath = useLocalePath()
const phone = ref('')
const password = ref('')
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  try {
    await api.post('/auth/login/', { identifier: phone.value, password: password.value })
    await refresh()
    // Resume a guardian invitation that was opened before logging in.
    const pendingInvite = sessionStorage.getItem('uz_pending_guardian_invite')
    await navigateTo(localePath(pendingInvite ? '/guardian-invite' : '/parent'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('login.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <UiField id="phone" v-model="phone" :label="t('login.phone')" type="tel" inputmode="tel" autocomplete="tel" required />
      <UiField id="password" v-model="password" :label="t('login.password')" type="password" autocomplete="current-password" required />
      <UiButton type="submit">{{ t('login.submit') }}</UiButton>
    </form>
  </section>
</template>
