<script setup lang="ts">
/**
 * Passwordless parent sign-in / sign-up and method linking (ADR-0012).
 * Telegram one-click: start a challenge, open the bot via deep link, poll until the parent confirms in Telegram,
 * then this same browser exchanges the challenge for a session. "Or with a code": the bot sends a 6-digit code.
 * E-mail: a 6-digit code is sent to the address. The browser never sees tokens other than the challenge id; the
 * challenge is bound to this browser's session on the server.
 */
type Purpose = 'LOGIN' | 'LINK'
type Step = 'choose' | 'telegram' | 'telegram-code' | 'email' | 'email-code' | 'register'
interface Start { challenge_id: string; expires_at: string; deep_link?: string }
interface Result { result: 'signed_in' | 'registration_required' | 'linked' }

const props = withDefaults(defineProps<{ purpose?: Purpose }>(), { purpose: 'LOGIN' })
const emit = defineEmits<{ done: [result: Result['result']] }>()

const { t, locale } = useI18n()
const api = useApi()

const methods = ref<string[] | null>(null)
const step = ref<Step>('choose')
const challenge = ref<Start | null>(null)
const email = ref('')
const code = ref('')
const fullName = ref('')
const error = ref<string | null>(null)
const info = ref<string | null>(null)
const busy = ref(false)
let poll: ReturnType<typeof setInterval> | null = null

const hasTelegram = computed(() => !!methods.value?.some((m) => m === 'telegram' || m === 'telegram_otp'))
const hasTelegramClick = computed(() => !!methods.value?.includes('telegram'))
const hasTelegramCode = computed(() => !!methods.value?.includes('telegram_otp'))
const hasEmail = computed(() => !!methods.value?.includes('email_otp'))
const hasSms = computed(() => !!methods.value?.includes('sms'))

onMounted(async () => {
  try {
    methods.value = (await api.get<{ methods: string[] }>('/auth/methods/')).methods
  } catch {
    methods.value = []
  }
})
onBeforeUnmount(stopPolling)

function stopPolling() {
  if (poll) clearInterval(poll)
  poll = null
}

function reset() {
  stopPolling()
  if (challenge.value) {
    api.post(`/auth/challenges/${challenge.value.challenge_id}/cancel/`).catch(() => undefined)
  }
  challenge.value = null
  code.value = ''
  error.value = null
  info.value = null
  step.value = 'choose'
}

async function finish(result: Result['result']) {
  stopPolling()
  challenge.value = null
  if (result === 'registration_required') {
    step.value = 'register'
    return
  }
  emit('done', result)
}

async function complete(withCode: boolean) {
  if (!challenge.value) return
  busy.value = true
  error.value = null
  try {
    const body = withCode ? { code: code.value } : {}
    const res = await api.post<Result>(`/auth/challenges/${challenge.value.challenge_id}/complete/`, body)
    await finish(res.result)
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}

async function startTelegram() {
  error.value = null
  busy.value = true
  try {
    challenge.value = await api.post<Start>('/auth/telegram/start/', { purpose: props.purpose })
    step.value = hasTelegramClick.value ? 'telegram' : 'telegram-code'
    if (hasTelegramClick.value) {
      poll = setInterval(checkStatus, 2000)
    }
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}

async function checkStatus() {
  if (!challenge.value || busy.value) return
  try {
    const { status } = await api.get<{ status: string }>(`/auth/challenges/${challenge.value.challenge_id}/`)
    if (status === 'APPROVED') {
      stopPolling()
      await complete(false)
    } else if (status === 'CANCELLED' || status === 'EXPIRED') {
      stopPolling()
      challenge.value = null
      error.value = status === 'CANCELLED' ? 'auth.cancelled' : 'auth.expired'
      step.value = 'choose'
    }
  } catch {
    stopPolling()
    challenge.value = null
    error.value = 'auth.expired'
    step.value = 'choose'
  }
}

async function sendEmailCode() {
  error.value = null
  busy.value = true
  try {
    challenge.value = await api.post<Start>('/auth/email/start/', { email: email.value, purpose: props.purpose })
    step.value = 'email-code'
    info.value = 'auth.emailSent'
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
    await api.post('/auth/parent/register/passwordless/', { full_name: fullName.value, preferred_locale: locale.value })
    emit('done', 'signed_in')
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="flex flex-col gap-4" data-testid="auth-panel">
    <ErrorAlert :message-key="error" />
    <p v-if="info" role="status" class="rounded-xl bg-surface-sky p-3">{{ t(info) }}</p>

    <p v-if="methods === null" class="text-ink-muted">{{ t('common.loading') }}</p>

    <template v-else-if="step === 'choose'">
      <p v-if="!hasTelegram && !hasEmail" class="text-ink-muted" data-testid="no-methods">{{ t('auth.noMethods') }}</p>
      <UiButton v-if="hasTelegram" data-testid="auth-telegram" :disabled="busy" @click="startTelegram">
        {{ t('auth.withTelegram') }}
      </UiButton>
      <UiButton v-if="hasEmail" variant="secondary" data-testid="auth-email" @click="step = 'email'">
        {{ t('auth.withEmail') }}
      </UiButton>
      <slot name="extra" :has-sms="hasSms" />
    </template>

    <template v-else-if="step === 'telegram' && challenge">
      <p>{{ t('auth.telegramSteps') }}</p>
      <a
        :href="challenge.deep_link"
        target="_blank"
        rel="noopener noreferrer"
        class="flex min-h-12 items-center justify-center rounded-2xl bg-brand px-6 text-lg font-bold text-white hover:bg-brand-hover"
        data-testid="telegram-open"
      >{{ t('auth.openTelegram') }}</a>
      <p role="status" class="flex items-center gap-2 text-ink-muted" data-testid="telegram-waiting">
        <UstozjonMascot state="thinking" :size="40" />{{ t('auth.waitingTelegram') }}
      </p>
      <button
        v-if="hasTelegramCode"
        type="button"
        class="min-h-11 font-bold text-brand underline"
        data-testid="telegram-use-code"
        @click="step = 'telegram-code'"
      >
        {{ t('auth.orWithCode') }}
      </button>
      <button type="button" class="min-h-11 text-ink-muted underline" @click="reset">{{ t('auth.cancel') }}</button>
    </template>

    <form v-else-if="step === 'telegram-code' && challenge" class="flex flex-col gap-4" @submit.prevent="complete(true)">
      <p>{{ t('auth.telegramCodeSteps') }}</p>
      <a
        :href="challenge.deep_link"
        target="_blank"
        rel="noopener noreferrer"
        class="font-bold text-brand underline"
      >{{ t('auth.openTelegram') }}</a>
      <UiField id="tg-code" v-model="code" :label="t('auth.code')" inputmode="numeric" autocomplete="one-time-code" :maxlength="6" required />
      <UiButton type="submit" :disabled="busy">{{ t('auth.continue') }}</UiButton>
      <button type="button" class="min-h-11 text-ink-muted underline" @click="reset">{{ t('auth.cancel') }}</button>
    </form>

    <form v-else-if="step === 'email'" class="flex flex-col gap-4" @submit.prevent="sendEmailCode">
      <UiField id="auth-email" v-model="email" :label="t('auth.email')" type="email" inputmode="email" autocomplete="email" required />
      <UiButton type="submit" :disabled="busy">{{ t('auth.sendCode') }}</UiButton>
      <button type="button" class="min-h-11 text-ink-muted underline" @click="reset">{{ t('common.back') }}</button>
    </form>

    <form v-else-if="step === 'email-code'" class="flex flex-col gap-4" @submit.prevent="complete(true)">
      <p class="text-base text-ink-muted" data-testid="mail-notice">{{ t('auth.checkInbox') }}</p>
      <UiField id="email-code" v-model="code" :label="t('auth.code')" inputmode="numeric" autocomplete="one-time-code" :maxlength="6" required />
      <UiButton type="submit" :disabled="busy">{{ t('auth.continue') }}</UiButton>
      <button type="button" class="min-h-11 text-ink-muted underline" @click="reset">{{ t('auth.cancel') }}</button>
    </form>

    <form v-else-if="step === 'register'" class="flex flex-col gap-4" @submit.prevent="register">
      <p>{{ t('auth.registerIntro') }}</p>
      <UiField id="full_name" v-model="fullName" :label="t('auth.fullName')" autocomplete="name" required />
      <UiButton type="submit" :disabled="busy">{{ t('auth.createAccount') }}</UiButton>
    </form>
  </div>
</template>
