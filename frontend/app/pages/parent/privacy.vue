<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

interface DataRequest {
  id: string
  kind: 'EXPORT' | 'DELETE'
  subject: 'ACCOUNT' | 'CHILD'
  child_id: string | null
  status: 'PENDING' | 'READY' | 'SCHEDULED' | 'COMPLETED' | 'CANCELLED' | 'EXPIRED'
  scheduled_for: string | null
  completed_at: string | null
  expires_at: string | null
  created_at: string
}
interface Child { id: string; display_name: string }

const { t } = useI18n()
const api = useApi()
const { date } = useFormat()
const localePath = useLocalePath()
const requests = ref<DataRequest[]>([])
const children = ref<Child[]>([])
const deleteTarget = ref<string>('')
const confirmed = ref(false)
const password = ref('')
const error = ref<string | null>(null)
const info = ref<string | null>(null)

const childName = (id: string | null) => children.value.find((c) => c.id === id)?.display_name ?? ''

async function load() {
  try {
    requests.value = (await api.get<{ results: DataRequest[] }>('/parent/data-requests/')).results
    children.value = (await api.get<{ results: Child[] }>('/parent/children/')).results
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function create(body: { kind: string; subject: string; child_id?: string }, infoKey: string) {
  error.value = null
  info.value = null
  try {
    await api.post('/parent/data-requests/', { ...body, password: password.value }, { 'Idempotency-Key': newIdempotencyKey() })
    password.value = ''
    confirmed.value = false
    deleteTarget.value = ''
    await load()
    info.value = infoKey
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

function requestExport() {
  return create({ kind: 'EXPORT', subject: 'ACCOUNT' }, 'privacy.exportRequested')
}

function requestDeletion() {
  if (!confirmed.value || !deleteTarget.value || !password.value) return
  const body =
    deleteTarget.value === 'ACCOUNT'
      ? { kind: 'DELETE', subject: 'ACCOUNT' }
      : { kind: 'DELETE', subject: 'CHILD', child_id: deleteTarget.value }
  return create(body, 'privacy.deletionScheduled')
}

async function download(r: DataRequest) {
  try {
    const data = await api.get<unknown>(`/parent/data-requests/${r.id}/download/`)
    const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' }))
    const a = document.createElement('a')
    a.href = url
    a.download = `ustozjon-export-${r.id}.json`
    a.click()
    URL.revokeObjectURL(url)
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function cancel(r: DataRequest) {
  try {
    await api.post(`/parent/data-requests/${r.id}/cancel/`)
    await load()
    info.value = 'privacy.cancelled'
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

onMounted(load)
</script>

<template>
  <div class="flex flex-col gap-6">
    <NuxtLink :to="localePath('/parent')" class="font-bold text-brand underline">{{ t('common.back') }}</NuxtLink>
    <h1 class="text-2xl font-bold">{{ t('privacy.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <p v-if="info" role="status" class="font-bold text-success">{{ t(info) }}</p>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <UiField
        id="reauth-password"
        v-model="password"
        :label="t('privacy.password')"
        :hint="t('privacy.passwordHint')"
        type="password"
        autocomplete="current-password"
      />
    </section>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('privacy.exportTitle') }}</h2>
      <p class="text-base text-ink-muted">{{ t('privacy.exportHint') }}</p>
      <UiButton data-testid="request-export" :disabled="!password" @click="requestExport">{{ t('privacy.exportButton') }}</UiButton>
    </section>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('privacy.deleteTitle') }}</h2>
      <p class="text-base text-ink-muted">{{ t('privacy.deleteHint') }}</p>
      <label for="delete-target" class="font-bold">{{ t('privacy.deleteWhat') }}</label>
      <select
        id="delete-target"
        v-model="deleteTarget"
        class="min-h-12 rounded-xl border-2 border-border-control bg-surface px-4 text-lg"
      >
        <option value="" disabled>{{ t('privacy.choose') }}</option>
        <option v-for="c in children" :key="c.id" :value="c.id">{{ t('privacy.childProfile', { name: c.display_name }) }}</option>
        <option value="ACCOUNT">{{ t('privacy.wholeAccount') }}</option>
      </select>
      <label class="flex items-start gap-3">
        <input v-model="confirmed" type="checkbox" class="mt-1 size-6" data-testid="confirm-delete">
        <span>{{ t('privacy.confirm') }}</span>
      </label>
      <UiButton variant="secondary" :disabled="!confirmed || !deleteTarget || !password" data-testid="request-delete" @click="requestDeletion">
        {{ t('privacy.deleteButton') }}
      </UiButton>
    </section>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('privacy.historyTitle') }}</h2>
      <p v-if="requests.length === 0" class="text-ink-muted">{{ t('privacy.noRequests') }}</p>
      <ul class="flex flex-col gap-3">
        <li v-for="r in requests" :key="r.id" class="flex flex-col gap-2 rounded-2xl bg-surface-violet p-4" data-testid="data-request">
          <span class="font-bold">
            {{ t(`privacy.kind.${r.kind}`) }} ·
            {{ r.subject === 'CHILD' ? t('privacy.childProfile', { name: childName(r.child_id) }) : t('privacy.wholeAccount') }}
          </span>
          <span>{{ t(`privacy.status.${r.status}`) }}</span>
          <span v-if="r.status === 'SCHEDULED'" class="text-base text-ink-muted">
            {{ t('privacy.scheduledFor', { date: date(r.scheduled_for) }) }}
          </span>
          <span v-if="r.status === 'READY'" class="text-base text-ink-muted">
            {{ t('privacy.expiresAt', { date: date(r.expires_at) }) }}
          </span>
          <UiButton v-if="r.status === 'READY'" @click="download(r)">{{ t('privacy.download') }}</UiButton>
          <UiButton v-if="r.status === 'SCHEDULED'" variant="secondary" @click="cancel(r)">{{ t('privacy.cancel') }}</UiButton>
        </li>
      </ul>
    </section>
  </div>
</template>
