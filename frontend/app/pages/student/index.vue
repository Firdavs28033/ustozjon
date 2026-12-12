<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'STUDENT' })
const { t } = useI18n()
const { me } = useSession()
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface-violet p-6" data-testid="student-home">
    <h1 class="text-3xl font-bold">{{ t('student.welcome', { name: me?.display_name ?? '' }) }}</h1>
    <p>{{ t('student.comingSoon') }}</p>
  </section>
</template>
