<script setup lang="ts">
const props = defineProps<{ status: string | null; outdated?: boolean }>()
const { t } = useI18n()
const tone = computed(() => {
  switch (props.status) {
    case 'PUBLISHED':
      return 'bg-[#E3F5EC] text-success'
    case 'IN_REVIEW':
      return 'bg-surface-violet text-brand'
    case 'APPROVED':
      return 'bg-surface-sky text-ink'
    case 'ARCHIVED':
      return 'bg-[#EEEDF2] text-ink-muted'
    default:
      return 'bg-[#FFF3D6] text-[#805200]'
  }
})
</script>

<template>
  <span class="inline-flex items-center gap-1 whitespace-nowrap rounded-full px-2.5 py-0.5 text-sm font-bold" :class="tone" :data-status="status ?? 'NONE'">
    {{ status ? t(`status.${status}`) : t('status.NONE') }}
    <span v-if="outdated" class="text-danger">· {{ t('status.OUTDATED') }}</span>
  </span>
</template>
