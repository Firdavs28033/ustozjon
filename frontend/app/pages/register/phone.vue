<script setup lang="ts">
const { t } = useI18n()
const api = useApi()
const { refresh } = useSession()
const localePath = useLocalePath()
const { locale } = useI18n()

const phone = ref('')
const code = ref('')
const fullName = ref('')
const password = ref('')
const codeSent = ref(false)
const error = ref<string | null>(null)
const busy = ref(false)

async function sendCode() {
  error.value = null
  busy.value = true
  try {
    await api.post('/auth/otp/request/', { phone: phone.value, purpose: 'REGISTER' })
    codeSent.value = true
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}

async function register() {
  error.value = null
  busy.value = true
  try {
    await api.post('/auth/parent/register/', {
      phone: phone.value,
      otp_code: code.value,
      full_name: fullName.value,
      password: password.value,
      preferred_locale: locale.value,
    })
    await refresh()
    await navigateTo(localePath('/parent'))
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('register.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <form v-if="!codeSent" class="flex flex-col gap-4" @submit.prevent="sendCode">
      <UiField id="phone" v-model="phone" :label="t('register.phone')" :hint="t('register.phoneHint')" type="tel" inputmode="tel" autocomplete="tel" required />
      <UiButton type="submit" :disabled="busy">{{ t('register.sendCode') }}</UiButton>
    </form>
    <form v-else class="flex flex-col gap-4" @submit.prevent="register">
      <p class="rounded-xl bg-surface-sky p-3">{{ t('register.codeSent') }}</p>
      <p class="text-base text-ink-muted" data-testid="mock-notice">{{ t('register.mockNotice') }}</p>
      <UiField id="otp" v-model="code" :label="t('register.code')" inputmode="numeric" autocomplete="one-time-code" :maxlength="6" required />
      <UiField id="full_name" v-model="fullName" :label="t('register.fullName')" autocomplete="name" required />
      <UiField id="password" v-model="password" :label="t('register.password')" :hint="t('register.passwordHint')" type="password" autocomplete="new-password" required />
      <UiButton type="submit" :disabled="busy">{{ t('register.submit') }}</UiButton>
    </form>
  </section>
</template>
