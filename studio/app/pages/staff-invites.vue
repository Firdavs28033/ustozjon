<script setup lang="ts">
definePageMeta({ layout: 'studio' })
interface Invite {
  id: string
  email: string
  role: string
  status: 'PENDING' | 'ACCEPTED' | 'REVOKED' | 'EXPIRED'
  expires_at: string
  accepted_at: string | null
  created_at: string
}

// Must match STAFF_INVITABLE_ROLES on the server, which is authoritative. SUPER_ADMIN is never invitable.
const ROLES = ['HEAD_TEACHER', 'TEACHER', 'CONTENT_EDITOR', 'MODERATOR', 'SUPPORT']

const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const invites = ref<Invite[]>([])
const email = ref('')
const role = ref('TEACHER')
const sent = ref(false)
const error = ref<string | null>(null)

// Numeric dd.mm.yyyy, hh:mm for both languages (browsers often lack Uzbek month names).
const dateFormat = new Intl.DateTimeFormat('ru-RU', {
  day: '2-digit',
  month: '2-digit',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
})
const fmt = (v: string) => dateFormat.format(new Date(v))

async function load() {
  try {
    invites.value = (await api.get<{ results: Invite[] }>('/studio/staff-invites/')).results
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.mfa_required') await navigateTo(localePath('/mfa'))
  }
}

async function create() {
  error.value = null
  sent.value = false
  try {
    await api.post('/studio/staff-invites/', { email: email.value, role: role.value })
    email.value = ''
    await load()
    sent.value = true
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function revoke(invite: Invite) {
  try {
    await api.post(`/studio/staff-invites/${invite.id}/revoke/`)
    await load()
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

onMounted(load)
</script>

<template>
  <div class="flex flex-col gap-6">
    <NuxtLink :to="localePath('/home')" class="font-bold text-brand underline">{{ t('common.back') }}</NuxtLink>
    <h1 class="text-2xl font-bold">{{ t('invites.title') }}</h1>
    <ErrorAlert :message-key="error" />

    <section class="flex flex-col gap-3 rounded-2xl bg-surface p-6">
      <h2 class="text-xl font-bold">{{ t('invites.newTitle') }}</h2>
      <p class="text-ink-muted">{{ t('invites.hint') }}</p>
      <form class="flex flex-col gap-4" @submit.prevent="create">
        <UiField id="invite-email" v-model="email" :label="t('invites.email')" type="email" inputmode="email" autocomplete="off" required />
        <label for="invite-role" class="font-bold">{{ t('invites.role') }}</label>
        <select id="invite-role" v-model="role" class="min-h-12 rounded-xl border-2 border-border-control bg-surface px-4 text-lg">
          <option v-for="r in ROLES" :key="r" :value="r">{{ t(`roles.${r}`) }}</option>
        </select>
        <UiButton type="submit">{{ t('invites.send') }}</UiButton>
      </form>
      <p v-if="sent" role="status" class="font-bold text-success">{{ t('invites.sent') }}</p>
    </section>

    <section class="flex flex-col gap-3 rounded-2xl bg-surface p-6">
      <h2 class="text-xl font-bold">{{ t('invites.listTitle') }}</h2>
      <p v-if="invites.length === 0" class="text-ink-muted">{{ t('invites.empty') }}</p>
      <table v-else class="w-full text-left">
        <thead>
          <tr>
            <th class="p-2">{{ t('invites.email') }}</th>
            <th class="p-2">{{ t('invites.role') }}</th>
            <th class="p-2">{{ t('invites.statusLabel') }}</th>
            <th class="p-2">{{ t('invites.expires') }}</th>
            <th class="p-2"><span class="sr-only">{{ t('invites.actions') }}</span></th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="i in invites" :key="i.id" class="border-t border-border" data-testid="invite-row">
            <td class="p-2">{{ i.email }}</td>
            <td class="p-2">{{ t(`roles.${i.role}`) }}</td>
            <td class="p-2">{{ t(`invites.status.${i.status}`) }}</td>
            <td class="p-2">{{ fmt(i.expires_at) }}</td>
            <td class="p-2">
              <button v-if="i.status === 'PENDING'" type="button" class="font-bold text-brand underline" @click="revoke(i)">
                {{ t('invites.revoke') }}
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </section>
  </div>
</template>
