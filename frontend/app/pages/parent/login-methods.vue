<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

interface Method { id: string; provider: 'TELEGRAM' | 'EMAIL' | 'PHONE' | 'GOOGLE'; label: string; verified_at: string; last_used_at: string | null }

const { t } = useI18n()
const api = useApi()
const { date } = useFormat()
const localePath = useLocalePath()
const methods = ref<Method[]>([])
const adding = ref(false)
const error = ref<string | null>(null)
const info = ref<string | null>(null)

async function load() {
  try {
    methods.value = (await api.get<{ results: Method[] }>('/me/login-methods/')).results
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
onMounted(load)

function reauthHint(key: string | null) {
  // Adding or removing a method needs a sign-in within the last 10 minutes (ADR-0012).
  return key === 'errors.reauth_required' ? 'loginMethods.reauth' : key
}

async function remove(m: Method) {
  error.value = null
  info.value = null
  try {
    await api.del(`/me/login-methods/${m.id}/`)
    info.value = 'loginMethods.removed'
    await load()
  } catch (e) {
    error.value = reauthHint(problemMessageKey(e))
  }
}

async function onLinked() {
  adding.value = false
  info.value = 'loginMethods.added'
  await load()
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('loginMethods.title') }}</h1>
    <p class="text-ink-muted">{{ t('loginMethods.intro') }}</p>
    <ErrorAlert :message-key="error" />
    <p v-if="info" role="status" class="rounded-xl bg-surface-sky p-3">{{ t(info) }}</p>
    <NuxtLink v-if="error === 'loginMethods.reauth'" :to="localePath('/login')" class="font-bold text-brand underline">
      {{ t('loginMethods.signInAgain') }}
    </NuxtLink>
    <ul class="flex flex-col gap-3">
      <li v-for="m in methods" :key="m.id" class="flex flex-wrap items-center justify-between gap-3 rounded-xl border-2 border-border p-3" data-testid="login-method">
        <div>
          <p class="font-bold">{{ t(`loginMethods.provider.${m.provider}`) }} · {{ m.label }}</p>
          <p class="text-base text-ink-muted">{{ t('loginMethods.lastUsed') }}: {{ m.last_used_at ? date(m.last_used_at) : '—' }}</p>
        </div>
        <button type="button" class="min-h-11 px-3 font-bold text-danger underline" :disabled="methods.length <= 1" @click="remove(m)">
          {{ t('loginMethods.remove') }}
        </button>
      </li>
    </ul>
    <UiButton v-if="!adding" variant="secondary" data-testid="add-method" @click="adding = true">{{ t('loginMethods.add') }}</UiButton>
    <AuthPanel v-else purpose="LINK" @done="onLinked" />
    <NuxtLink :to="localePath('/parent')" class="font-bold text-brand underline">{{ t('common.back') }}</NuxtLink>
  </section>
</template>
