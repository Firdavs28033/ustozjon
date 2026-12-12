<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

interface ConsentDoc { code: string; version: number; title: string; body_md: string; is_legal_draft: boolean }
interface ConsentRecord { id: string; code: string; version: number; withdrawn_at: string | null }
interface Child { id: string; username: string; display_name: string; grade: number }

const { t, locale } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const docs = ref<ConsentDoc[]>([])
const consents = ref<ConsentRecord[]>([])
const children = ref<Child[]>([])
const error = ref<string | null>(null)
const unread = ref(0)

const granted = computed(() => new Set(consents.value.filter((c) => !c.withdrawn_at).map((c) => `${c.code}:${c.version}`)))
const allGranted = computed(() => docs.value.length > 0 && docs.value.every((d) => granted.value.has(`${d.code}:${d.version}`)))

async function load() {
  try {
    docs.value = (await api.get<{ results: ConsentDoc[] }>('/parent/consent-documents/')).results
    consents.value = (await api.get<{ results: ConsentRecord[] }>('/parent/consents/')).results
    children.value = (await api.get<{ results: Child[] }>('/parent/children/')).results
    unread.value = (await api.get<{ unread: number }>('/me/notifications/')).unread
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function accept(doc: ConsentDoc) {
  try {
    await api.post('/parent/consents/', { code: doc.code, version: doc.version })
    await load()
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function handoff(child: Child) {
  try {
    const { token } = await api.post<{ token: string }>(`/parent/children/${child.id}/handoff/`)
    await api.post('/auth/student/handoff/', { token })
    await useSession().refresh()
    await navigateTo(localePath('/student'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

watch(locale, load)
onMounted(load)
</script>

<template>
  <div class="flex flex-col gap-6">
    <h1 class="text-2xl font-bold">{{ t('parent.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <nav class="flex flex-wrap gap-4" :aria-label="t('parent.title')">
      <NuxtLink :to="localePath('/parent/notifications')" class="font-bold text-brand underline" data-testid="nav-notifications">
        {{ t('parent.notifications', { n: unread }) }}
      </NuxtLink>
      <NuxtLink :to="localePath('/parent/privacy')" class="font-bold text-brand underline">{{ t('parent.privacy') }}</NuxtLink>
      <NuxtLink :to="localePath('/parent/login-methods')" class="font-bold text-brand underline" data-testid="nav-login-methods">{{ t('parent.loginMethods') }}</NuxtLink>
    </nav>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('parent.consentTitle') }}</h2>
      <article v-for="doc in docs" :key="doc.code" class="flex flex-col gap-2 rounded-2xl border border-border p-4" :data-testid="`consent-${doc.code}`">
        <h3 class="font-bold">{{ doc.title }}</h3>
        <p class="whitespace-pre-line text-base">{{ doc.body_md }}</p>
        <p v-if="doc.is_legal_draft" class="text-base font-bold text-warning">{{ t('parent.consentDraft') }}</p>
        <p v-if="granted.has(`${doc.code}:${doc.version}`)" class="font-bold text-success">✓ {{ t('parent.accepted') }}</p>
        <UiButton v-else variant="secondary" @click="accept(doc)">{{ t('parent.accept') }}</UiButton>
      </article>
    </section>

    <section class="flex flex-col gap-3 rounded-3xl bg-surface p-5">
      <h2 class="text-xl font-bold">{{ t('parent.childrenTitle') }}</h2>
      <p v-if="children.length === 0" class="text-ink-muted">{{ t('parent.noChildren') }}</p>
      <ul class="flex flex-col gap-3">
        <li v-for="child in children" :key="child.id" class="flex flex-col gap-2 rounded-2xl bg-surface-violet p-4" data-testid="child-row">
          <span class="font-bold">{{ child.display_name }}</span>
          <span class="text-base text-ink-muted">{{ child.username }}</span>
          <UiButton variant="secondary" @click="handoff(child)">{{ t('parent.handoff') }}</UiButton>
          <NuxtLink :to="localePath(`/parent/children/${child.id}/guardians`)" class="font-bold text-brand underline">
            {{ t('parent.guardians') }}
          </NuxtLink>
        </li>
      </ul>
      <p v-if="!allGranted" class="text-ink-muted">{{ t('parent.consentFirst') }}</p>
      <NuxtLink v-else :to="localePath('/parent/children/new')" data-testid="add-child">
        <UiButton>{{ t('parent.addChild') }}</UiButton>
      </NuxtLink>
    </section>
  </div>
</template>
