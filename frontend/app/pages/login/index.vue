<script setup lang="ts">
// Parent sign-in and sign-up in one place (ADR-0012). Children use /child-login; staff use Ustozjon Studio.
const { t } = useI18n()
const localePath = useLocalePath()
const { refresh } = useSession()
useHead({ title: () => `${t('auth.title')} · ${t('common.appName')}` })

async function onDone() {
  await refresh()
  // Resume a guardian invitation that was opened before signing in.
  const pendingInvite = import.meta.client ? sessionStorage.getItem('uz_pending_guardian_invite') : null
  await navigateTo(localePath(pendingInvite ? '/guardian-invite' : '/parent'))
}
</script>

<template>
  <section class="mx-auto flex w-full max-w-md flex-col gap-5 rounded-3xl bg-surface p-6 shadow-sm">
    <div class="flex flex-col items-center gap-2 text-center">
      <UstozjonMascot state="greeting" />
      <h1 class="text-2xl font-bold">{{ t('auth.title') }}</h1>
      <p class="text-ink-muted">{{ t('auth.subtitle') }}</p>
    </div>
    <AuthPanel purpose="LOGIN" @done="onDone">
      <template #extra="{ hasSms }">
        <NuxtLink :to="localePath('/login/password')" class="text-center font-bold text-brand underline" data-testid="go-password-login">
          {{ t('auth.withPassword') }}
        </NuxtLink>
        <NuxtLink v-if="hasSms" :to="localePath('/register/phone')" class="text-center font-bold text-brand underline">
          {{ t('auth.withPhone') }}
        </NuxtLink>
      </template>
    </AuthPanel>
    <NuxtLink
      :to="localePath('/child-login')"
      class="rounded-2xl bg-surface-sky p-4 text-center font-bold text-ink"
      data-testid="go-child-login"
    >
      {{ t('auth.childLink') }}
    </NuxtLink>
    <p class="text-center text-base text-ink-muted">{{ t('auth.agree') }}</p>
    <nav class="flex justify-center gap-4 text-base" :aria-label="t('auth.footerNav')">
      <NuxtLink :to="localePath('/privacy')" class="text-brand underline" data-testid="go-privacy">{{ t('auth.privacy') }}</NuxtLink>
      <NuxtLink :to="localePath('/help')" class="text-brand underline" data-testid="go-help">{{ t('auth.help') }}</NuxtLink>
    </nav>
  </section>
</template>
