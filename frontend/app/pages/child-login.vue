<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const { refresh } = useSession()
const localePath = useLocalePath()
const username = ref('')
const pin = ref('')
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  try {
    await api.post('/auth/student/login/', { username: username.value, pin: pin.value })
    await refresh()
    await navigateTo(localePath('/student'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface-sky p-6">
    <h1 class="text-2xl font-bold">{{ t('childLogin.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <UiField id="username" v-model="username" :label="t('childLogin.username')" autocomplete="username" required />
      <UiField id="pin" v-model="pin" :label="t('childLogin.pin')" type="password" inputmode="numeric" autocomplete="current-password" :maxlength="6" required />
      <UiButton type="submit">{{ t('childLogin.submit') }}</UiButton>
    </form>
  </section>
</template>
