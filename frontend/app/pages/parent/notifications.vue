<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

interface Notification {
  id: string
  kind: string
  params: Record<string, string | number>
  created_at: string
  read_at: string | null
}

const KNOWN_KINDS = [
  'CHILD_ACCOUNT_LOCKED',
  'GUARDIAN_INVITE_ACCEPTED',
  'GUARDIAN_LINK_APPROVED',
  'DATA_EXPORT_READY',
  'DELETION_SCHEDULED',
  'DELETION_CANCELLED',
  'CHILDREN_SUSPENDED_CONSENT_WITHDRAWN',
]

const { t } = useI18n()
const api = useApi()
const { date } = useFormat()
const localePath = useLocalePath()
const items = ref<Notification[]>([])
const unread = ref(0)
const error = ref<string | null>(null)

function message(n: Notification): string {
  const key = KNOWN_KINDS.includes(n.kind) ? n.kind : 'UNKNOWN'
  const params = { ...n.params, scheduled_for: date(n.params.scheduled_for as string | undefined) }
  return t(`notifications.kinds.${key}`, params)
}

async function load() {
  try {
    const body = await api.get<{ results: Notification[]; unread: number }>('/me/notifications/')
    items.value = body.results
    unread.value = body.unread
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function markRead(n: Notification) {
  try {
    await api.post(`/me/notifications/${n.id}/read/`)
    await load()
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function markAll() {
  try {
    await api.post('/me/notifications/read-all/')
    await load()
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

onMounted(load)
</script>

<template>
  <div class="flex flex-col gap-6">
    <NuxtLink :to="localePath('/parent')" class="font-bold text-brand underline">{{ t('common.back') }}</NuxtLink>
    <h1 class="text-2xl font-bold">{{ t('notifications.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <p class="text-ink-muted" data-testid="unread-count">{{ t('notifications.unread', { n: unread }) }}</p>
    <UiButton v-if="unread > 0" variant="secondary" @click="markAll">{{ t('notifications.markAll') }}</UiButton>
    <p v-if="items.length === 0" class="text-ink-muted">{{ t('notifications.empty') }}</p>
    <ul class="flex flex-col gap-3">
      <li
        v-for="n in items"
        :key="n.id"
        class="flex flex-col gap-2 rounded-2xl p-4"
        :class="n.read_at ? 'bg-surface' : 'bg-surface-violet'"
        data-testid="notification"
      >
        <p :class="n.read_at ? '' : 'font-bold'">{{ message(n) }}</p>
        <p class="text-base text-ink-muted">{{ date(n.created_at) }}</p>
        <NuxtLink
          v-if="n.kind === 'DATA_EXPORT_READY' || n.kind.startsWith('DELETION')"
          :to="localePath('/parent/privacy')"
          class="font-bold text-brand underline"
        >
          {{ t('notifications.openPrivacy') }}
        </NuxtLink>
        <NuxtLink
          v-else-if="n.kind === 'GUARDIAN_INVITE_ACCEPTED' && n.params.child_id"
          :to="localePath(`/parent/children/${n.params.child_id}/guardians`)"
          class="font-bold text-brand underline"
        >
          {{ t('notifications.openGuardians') }}
        </NuxtLink>
        <button v-if="!n.read_at" type="button" class="min-h-11 self-start font-bold text-brand underline" @click="markRead(n)">
          {{ t('notifications.markRead') }}
        </button>
      </li>
    </ul>
  </div>
</template>
