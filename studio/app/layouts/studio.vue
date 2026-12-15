<script setup lang="ts">
// Professional Studio shell (design package 05): violet navigation rail on desktop, compact top bar on mobile.
const { t } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const route = useRoute()
const menuOpen = ref(false)

const items = [
  { to: '/home', key: 'nav.home', icon: '◆' },
  { to: '/content', key: 'nav.content', icon: '◆' },
  { to: '/review', key: 'nav.review', icon: '◆' },
  { to: '/staff-invites', key: 'nav.staffInvites', icon: '◆' },
]

function active(to: string) {
  return route.path === localePath(to) || route.path.startsWith(`${localePath(to)}/`) || (to === '/content' && route.path.includes('/lessons/'))
}

watch(() => route.fullPath, () => (menuOpen.value = false))

async function logout() {
  await api.post('/auth/logout/').catch(() => undefined)
  await navigateTo(localePath('/'))
}
</script>

<template>
  <div class="min-h-screen lg:flex">
    <a href="#main" class="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:z-50 focus:rounded-xl focus:bg-surface focus:p-3">{{ t('nav.skip') }}</a>
    <aside class="bg-brand text-white lg:sticky lg:top-0 lg:flex lg:h-screen lg:w-64 lg:flex-col" :aria-label="t('nav.label')">
      <div class="flex items-center justify-between gap-2 p-4 lg:p-6">
        <NuxtLink :to="localePath('/home')" class="flex flex-col leading-tight">
          <span class="text-xl font-bold">{{ t('common.appName') }}</span>
          <span class="text-sm text-white/85">{{ t('nav.tagline') }}</span>
        </NuxtLink>
        <button type="button" class="min-h-11 rounded-xl border border-white/40 px-3 font-bold lg:hidden" :aria-expanded="menuOpen" aria-controls="studio-nav" @click="menuOpen = !menuOpen">
          {{ t('nav.menu') }}
        </button>
      </div>
      <nav id="studio-nav" class="flex-1 flex-col gap-1 px-3 pb-4 lg:flex" :class="menuOpen ? 'flex' : 'hidden'">
        <NuxtLink
          v-for="item in items"
          :key="item.to"
          :to="localePath(item.to)"
          class="flex min-h-11 items-center gap-3 rounded-xl px-3 font-bold"
          :class="active(item.to) ? 'bg-white text-brand' : 'text-white hover:bg-white/15'"
          :aria-current="active(item.to) ? 'page' : undefined"
          :data-testid="`nav-${item.to.slice(1)}`"
        >
          <span aria-hidden="true" class="w-5 text-center">{{ item.icon }}</span>
          {{ t(item.key) }}
        </NuxtLink>
      </nav>
      <p class="hidden px-6 pb-6 text-sm text-white/85 lg:block">{{ t('common.independent') }}</p>
    </aside>
    <div class="flex min-w-0 flex-1 flex-col">
      <header class="flex flex-wrap items-center justify-end gap-3 border-b border-border bg-surface px-4 py-3 lg:px-8">
        <LanguageSwitcher />
        <button type="button" class="min-h-11 px-3 font-bold text-brand underline" data-testid="logout" @click="logout">{{ t('common.logout') }}</button>
      </header>
      <main id="main" class="mx-auto w-full max-w-6xl flex-1 p-4 lg:p-8"><slot /></main>
    </div>
  </div>
</template>
