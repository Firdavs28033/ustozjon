<script setup lang="ts">
const { t } = useI18n()
const localePath = useLocalePath()
useHead({ title: () => t('common.appName') })
</script>

<template>
  <section class="flex flex-col gap-6 rounded-3xl bg-surface-violet p-6">
    <h1 class="text-3xl font-bold">{{ t('home.title') }}</h1>
    <p class="text-ink-muted">{{ t('home.subtitle') }}</p>
    <div class="flex flex-col gap-3">
      <NuxtLink :to="localePath('/child-login')" data-testid="go-child-login">
        <UiButton>{{ t('home.childLogin') }}</UiButton>
      </NuxtLink>
      <NuxtLink :to="localePath('/register')" data-testid="go-register">
        <UiButton variant="secondary">{{ t('home.parentStart') }}</UiButton>
      </NuxtLink>
      <NuxtLink :to="localePath('/login')" data-testid="go-login">
        <UiButton variant="secondary">{{ t('home.parentLogin') }}</UiButton>
      </NuxtLink>
    </div>
  </section>
</template>
