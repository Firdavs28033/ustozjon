<script setup lang="ts">
const model = defineModel<string>({ default: '' })
defineProps<{
  id: string
  label: string
  type?: string
  hint?: string
  autocomplete?: string
  inputmode?: 'text' | 'numeric' | 'tel' | 'email'
  maxlength?: number
  required?: boolean
}>()
</script>

<template>
  <div class="flex flex-col gap-1">
    <label :for="id" class="font-bold">{{ label }}</label>
    <input
      :id="id"
      v-model="model"
      :name="id"
      :type="type ?? 'text'"
      :autocomplete="autocomplete"
      :inputmode="inputmode"
      :maxlength="maxlength"
      :required="required"
      :aria-describedby="hint ? `${id}-hint` : undefined"
      class="min-h-12 rounded-xl border-2 border-border-control bg-surface px-4 text-lg hover:border-border-control-hover"
    >
    <p v-if="hint" :id="`${id}-hint`" class="text-base text-ink-muted">{{ hint }}</p>
  </div>
</template>
