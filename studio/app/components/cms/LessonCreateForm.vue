<script setup lang="ts">
import type { Locale } from '~/composables/useCms'

interface LessonType { code: string; can_create: boolean; implemented: boolean; placeholder_only: boolean; phase: number }
const props = defineProps<{ topicId: string }>()
const emit = defineEmits<{ close: [] }>()
const { t, locale } = useI18n()
const api = useApi()
const localePath = useLocalePath()

const types = ref<LessonType[]>([])
const lessonType = ref('TEXT')
const source = ref<Locale>((locale.value as Locale) ?? 'uz')
const title = ref('')
const error = ref<string | null>(null)
const busy = ref(false)

onMounted(async () => {
  types.value = (await api.get<{ results: LessonType[] }>('/studio/cms/lesson-types/')).results
})

async function create() {
  busy.value = true
  error.value = null
  try {
    const lesson = await api.post<{ id: string }>('/studio/cms/lessons/', {
      topic: props.topicId,
      lesson_type: lessonType.value,
      source_locale: source.value,
      title: title.value,
    })
    await navigateTo(localePath(`/lessons/${lesson.id}`))
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <ModalDialog :title="t('cms.create.lesson')" @close="emit('close')">
    <form class="flex flex-col gap-4" data-testid="lesson-form" @submit.prevent="create">
      <ErrorAlert :message-key="error" />
      <UiField id="lesson-title" v-model="title" :label="t('cms.form.title')" :maxlength="200" required />
      <fieldset class="flex flex-col gap-2">
        <legend class="mb-1 font-bold">{{ t('cms.form.lessonType') }}</legend>
        <label v-for="type in types" :key="type.code" class="flex min-h-11 items-center gap-2" :class="type.can_create ? '' : 'text-ink-muted'">
          <input v-model="lessonType" type="radio" name="lesson-type" :value="type.code" :disabled="!type.can_create" class="size-5 accent-brand">
          <span class="font-bold">{{ t(`lessonType.${type.code}`) }}</span>
          <span v-if="type.placeholder_only" class="text-sm">{{ t('cms.form.placeholderOnly') }}</span>
          <span v-else-if="!type.implemented" class="text-sm">{{ t('cms.form.laterPhase', { phase: type.phase }) }}</span>
        </label>
      </fieldset>
      <fieldset class="flex flex-col gap-2">
        <legend class="mb-1 font-bold">{{ t('cms.form.sourceLanguage') }}</legend>
        <label v-for="loc in LOCALES" :key="loc" class="flex min-h-11 items-center gap-2">
          <input v-model="source" type="radio" name="lesson-source" :value="loc" class="size-5 accent-brand">
          {{ t(`lang.${loc}`) }}
        </label>
      </fieldset>
      <div class="flex flex-col gap-2 sm:flex-row">
        <UiButton type="submit" :disabled="busy || !title.trim()" data-testid="lesson-create">{{ t('cms.actions.create') }}</UiButton>
        <UiButton variant="secondary" @click="emit('close')">{{ t('common.cancel') }}</UiButton>
      </div>
    </form>
  </ModalDialog>
</template>
