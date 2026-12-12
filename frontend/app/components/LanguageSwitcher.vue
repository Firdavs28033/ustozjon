<script setup lang="ts">
// Text labels only (owner decision OD-27): no flags or state symbols.
const { locale, locales, setLocale, t } = useI18n()
</script>

<template>
  <nav :aria-label="t('lang.label')" class="flex gap-2">
    <button
      v-for="l in locales"
      :key="l.code"
      type="button"
      class="min-h-11 rounded-full border px-4 text-base font-bold"
      :class="l.code === locale ? 'border-brand bg-brand text-white' : 'border-border-control bg-surface text-ink'"
      :aria-pressed="l.code === locale"
      :lang="l.code"
      :data-testid="`lang-${l.code}`"
      @click="setLocale(l.code)"
    >
      {{ l.name }}
    </button>
  </nav>
</template>
