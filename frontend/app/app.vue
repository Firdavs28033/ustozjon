<script setup lang="ts">
const head = useLocaleHead()
const { t } = useI18n()
// Default title and description for every page; pages may override the title.
useHead({
  htmlAttrs: { lang: () => head.value.htmlAttrs?.lang },
  title: () => t('common.appName'),
  meta: [{ name: 'description', content: () => t('home.subtitle') }],
})
</script>

<template>
  <NuxtLayout>
    <NuxtPage />
  </NuxtLayout>
</template>
