<script setup lang="ts">
withDefaults(defineProps<{ type?: 'button' | 'submit'; variant?: 'primary' | 'secondary'; disabled?: boolean }>(), {
  type: 'button',
  variant: 'primary',
  disabled: false,
})
</script>

<template>
  <button
    :type="type"
    :disabled="disabled"
    class="min-h-12 w-full rounded-2xl px-6 text-lg font-bold transition-colors disabled:opacity-60"
    :class="
      variant === 'primary'
        ? 'bg-brand text-white hover:bg-brand-hover'
        : 'border-2 border-brand bg-surface text-brand hover:bg-surface-violet'
    "
  >
    <slot />
  </button>
</template>
