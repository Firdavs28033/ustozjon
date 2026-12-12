<script setup lang="ts">
// The token arrives in the URL fragment, which browsers never send to servers; it is cleared from the address bar.
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const token = ref<string | null>(null)
const password = ref('')
const password2 = ref('')
const done = ref(false)
const error = ref<string | null>(null)

onMounted(() => {
  const match = window.location.hash.match(/token=([A-Za-z0-9_-]+)/)
  token.value = match ? match[1]! : null
  if (match) history.replaceState(null, '', window.location.pathname)
})

async function submit() {
  error.value = null
  if (password.value !== password2.value) {
    error.value = 'acceptInvite.mismatch'
    return
  }
  try {
    await api.post('/auth/staff/accept-invite/', { token: token.value, password: password.value })
    done.value = true
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="mx-auto flex max-w-md flex-col gap-4 rounded-2xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('acceptInvite.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <p v-if="!token" class="text-ink-muted">{{ t('acceptInvite.noToken') }}</p>
    <template v-else-if="done">
      <p role="status" class="font-bold text-success">{{ t('acceptInvite.done') }}</p>
      <NuxtLink :to="localePath('/')"><UiButton>{{ t('login.submit') }}</UiButton></NuxtLink>
    </template>
    <form v-else class="flex flex-col gap-4" @submit.prevent="submit">
      <p class="text-ink-muted">{{ t('acceptInvite.hint') }}</p>
      <UiField id="new-password" v-model="password" :label="t('acceptInvite.password')" type="password" autocomplete="new-password" required />
      <UiField id="new-password-2" v-model="password2" :label="t('acceptInvite.password2')" type="password" autocomplete="new-password" required />
      <UiButton type="submit">{{ t('acceptInvite.submit') }}</UiButton>
    </form>
  </section>
</template>
