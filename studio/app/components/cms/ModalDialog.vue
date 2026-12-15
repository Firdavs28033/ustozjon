<script setup lang="ts">
// Accessible modal: labelled, closes on Escape, focus moves into the dialog and returns afterwards.
const props = defineProps<{ title: string }>()
const emit = defineEmits<{ close: [] }>()
const { t } = useI18n()
const panel = ref<HTMLElement | null>(null)
let previous: HTMLElement | null = null
const titleId = `dlg-${Math.random().toString(36).slice(2, 9)}`

function onKey(e: KeyboardEvent) {
  if (e.key === 'Escape') emit('close')
}
onMounted(() => {
  previous = document.activeElement as HTMLElement | null
  document.addEventListener('keydown', onKey)
  nextTick(() => panel.value?.querySelector<HTMLElement>('input, textarea, select, button')?.focus())
})
onBeforeUnmount(() => {
  document.removeEventListener('keydown', onKey)
  previous?.focus()
})
</script>

<template>
  <div class="fixed inset-0 z-40 flex items-end justify-center bg-ink/40 p-0 sm:items-center sm:p-4" @click.self="emit('close')">
    <div ref="panel" role="dialog" aria-modal="true" :aria-labelledby="titleId" class="max-h-[92vh] w-full max-w-xl overflow-y-auto rounded-t-3xl bg-surface p-6 shadow-xl sm:rounded-3xl">
      <div class="mb-4 flex items-start justify-between gap-4">
        <h2 :id="titleId" class="text-xl font-bold">{{ props.title }}</h2>
        <button type="button" class="min-h-11 min-w-11 rounded-xl text-ink-muted hover:bg-canvas" :aria-label="t('common.close')" @click="emit('close')">✕</button>
      </div>
      <slot />
    </div>
  </div>
</template>
