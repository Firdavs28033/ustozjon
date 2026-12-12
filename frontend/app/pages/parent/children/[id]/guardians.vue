<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

interface Guardian {
  id: string
  guardian_name: string
  is_primary: boolean
  status: 'ACTIVE' | 'PENDING_INVITE' | 'REVOKED'
  created_via: string
}

const { t } = useI18n()
const api = useApi()
const route = useRoute()
const localePath = useLocalePath()
const childId = computed(() => String(route.params.id))
const guardians = ref<Guardian[]>([])
const phone = ref('+998')
const sent = ref(false)
const error = ref<string | null>(null)

async function load() {
  try {
    guardians.value = (await api.get<{ results: Guardian[] }>(`/parent/children/${childId.value}/guardians/`)).results
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function invite() {
  error.value = null
  sent.value = false
  try {
    await api.post(`/parent/children/${childId.value}/guardian-invites/`, { phone: phone.value })
    sent.value = true
    phone.value = '+998'
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function approve(g: Guardian) {
  try {
    await api.post(`/parent/children/${childId.value}/guardians/${g.id}/approve/`)
    await load()
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function revoke(g: Guardian) {
  try {
    await api.del(`/parent/children/${childId.value}/guardians/${g.id}/`)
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
    <h1 class="text-2xl font-bold">{{ t('guardians.title') }}</h1>
    <ErrorAlert :message-key="error" />

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <ul class="flex flex-col gap-3">
        <li v-for="g in guardians" :key="g.id" class="flex flex-col gap-2 rounded-2xl bg-surface-violet p-4" data-testid="guardian-row">
          <span class="font-bold">{{ g.guardian_name }}</span>
          <span class="text-base text-ink-muted">
            {{ g.is_primary ? t('guardians.primary') : t(`guardians.status.${g.status}`) }}
          </span>
          <UiButton v-if="g.status === 'PENDING_INVITE'" @click="approve(g)">{{ t('guardians.approve') }}</UiButton>
          <UiButton v-if="!g.is_primary && g.status !== 'REVOKED'" variant="secondary" @click="revoke(g)">
            {{ t('guardians.revoke') }}
          </UiButton>
        </li>
      </ul>
    </section>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('guardians.inviteTitle') }}</h2>
      <p class="text-base text-ink-muted">{{ t('guardians.inviteHint') }}</p>
      <form class="flex flex-col gap-4" @submit.prevent="invite">
        <UiField id="guardian-phone" v-model="phone" :label="t('guardians.phone')" type="tel" inputmode="tel" autocomplete="off" required />
        <UiButton type="submit">{{ t('guardians.send') }}</UiButton>
      </form>
      <p v-if="sent" role="status" class="font-bold text-success">{{ t('guardians.sent') }}</p>
    </section>
  </div>
</template>
