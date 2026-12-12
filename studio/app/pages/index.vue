<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const email = ref('')
const password = ref('')
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  try {
    await api.post('/auth/login/', { identifier: email.value, password: password.value })
    await navigateTo(localePath('/mfa'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="mx-auto flex max-w-md flex-col gap-4 rounded-2xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('login.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <UiField id="email" v-model="email" :label="t('login.email')" type="email" inputmode="email" autocomplete="username" required />
      <UiField id="password" v-model="password" :label="t('login.password')" type="password" autocomplete="current-password" required />
      <UiButton type="submit">{{ t('login.submit') }}</UiButton>
    </form>
  </section>
</template>
