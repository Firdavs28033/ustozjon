<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const uri = ref<string | null>(null)
const code = ref('')
const error = ref<string | null>(null)

async function startSetup() {
  error.value = null
  try {
    uri.value = (await api.post<{ provisioning_uri: string }>('/staff/mfa/totp/setup/')).provisioning_uri
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function verify() {
  error.value = null
  try {
    await api.post('/staff/mfa/totp/verify/', { code: code.value })
    await navigateTo(localePath('/home'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="mx-auto flex max-w-md flex-col gap-4 rounded-2xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('mfa.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <p class="text-ink-muted">{{ t('mfa.haveDevice') }}</p>
    <div v-if="uri" class="flex flex-col gap-2 rounded-xl bg-surface-violet p-3">
      <p>{{ t('mfa.setupIntro') }}</p>
      <p class="font-bold">{{ t('mfa.setupKey') }}</p>
      <code class="break-all text-sm">{{ uri }}</code>
    </div>
    <UiButton v-else variant="secondary" @click="startSetup">{{ t('mfa.start') }}</UiButton>
    <form class="flex flex-col gap-4" @submit.prevent="verify">
      <UiField id="code" v-model="code" :label="t('mfa.code')" inputmode="numeric" autocomplete="one-time-code" :maxlength="6" required />
      <UiButton type="submit">{{ t('mfa.verify') }}</UiButton>
    </form>
  </section>
</template>
