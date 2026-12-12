<script setup lang="ts">
// The invitation token arrives in the URL fragment (never sent to servers or logs) and is moved to
// sessionStorage so it survives a login redirect. It is removed after use.
const STORAGE_KEY = 'uz_pending_guardian_invite'

const { t } = useI18n()
const api = useApi()
const { me, refresh } = useSession()
const localePath = useLocalePath()
const token = ref<string | null>(null)
const done = ref(false)
const error = ref<string | null>(null)

onMounted(async () => {
  const match = window.location.hash.match(/token=([A-Za-z0-9_-]+)/)
  if (match) {
    sessionStorage.setItem(STORAGE_KEY, match[1]!)
    history.replaceState(null, '', window.location.pathname)
  }
  token.value = sessionStorage.getItem(STORAGE_KEY)
  if (!me.value) await refresh()
})

async function accept() {
  error.value = null
  try {
    await api.post('/parent/guardian-invites/accept/', { token: token.value })
    sessionStorage.removeItem(STORAGE_KEY)
    done.value = true
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.invite_invalid') sessionStorage.removeItem(STORAGE_KEY)
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('guardianInvite.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <p v-if="!token" class="text-ink-muted">{{ t('guardianInvite.noToken') }}</p>
    <template v-else-if="done">
      <p role="status" class="font-bold text-success">{{ t('guardianInvite.done') }}</p>
      <NuxtLink :to="localePath('/parent')" class="font-bold text-brand underline">{{ t('guardianInvite.toCabinet') }}</NuxtLink>
    </template>
    <template v-else-if="!me || me.kind !== 'PARENT'">
      <p>{{ t('guardianInvite.loginFirst') }}</p>
      <NuxtLink :to="localePath('/login')"><UiButton>{{ t('login.submit') }}</UiButton></NuxtLink>
      <NuxtLink :to="localePath('/register')" class="font-bold text-brand underline">{{ t('home.parentStart') }}</NuxtLink>
    </template>
    <template v-else>
      <p>{{ t('guardianInvite.explain') }}</p>
      <p v-if="error === 'errors.consent_required'">
        <NuxtLink :to="localePath('/parent')" class="font-bold text-brand underline">{{ t('guardianInvite.giveConsent') }}</NuxtLink>
      </p>
      <UiButton data-testid="accept-invite" @click="accept">{{ t('guardianInvite.accept') }}</UiButton>
    </template>
  </section>
</template>
