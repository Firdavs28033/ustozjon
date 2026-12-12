<script setup lang="ts">
const head = useLocaleHead()
const { t } = useI18n()
// Staff-only tool: titled, and kept out of search engines.
useHead({
  htmlAttrs: { lang: () => head.value.htmlAttrs?.lang },
  title: () => t('common.appName'),
  meta: [{ name: 'robots', content: 'noindex, nofollow' }],
})
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
