<script setup lang="ts">
defineProps<{ messageKey: string | null }>()
const { t } = useI18n()
</script>

<template>
  <p v-if="messageKey" role="alert" class="rounded-xl border-2 border-danger bg-surface p-3 font-bold text-danger">
    {{ t(messageKey) }}
  </p>
</template>
