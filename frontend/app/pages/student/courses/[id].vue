<script setup lang="ts">
import type { CourseOutline, OutlineLesson } from '~/composables/useLearn'

definePageMeta({ middleware: 'auth', kind: 'STUDENT' })
const { t, locale } = useI18n()
const api = useApi()
const route = useRoute()
const localePath = useLocalePath()

const course = ref<CourseOutline | null>(null)
const error = ref<string | null>(null)

async function load() {
  error.value = null
  try {
    course.value = await api.get<CourseOutline>(`/learn/courses/${encodeURIComponent(String(route.params.id))}/?locale=${locale.value}`)
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

onMounted(load)
watch(locale, load)

// A lesson missing in the selected language is labelled explicitly and opened in an available language only on
// the student's own choice; we never silently substitute another language.
function otherLocales(lesson: OutlineLesson) {
  return lesson.available_locales.filter((l) => l !== locale.value)
}
</script>

<template>
  <section class="flex flex-col gap-5">
    <NuxtLink :to="localePath('/student')" class="font-bold text-brand underline">{{ t('learn.backToCourses') }}</NuxtLink>
    <ErrorAlert :message-key="error" />
    <template v-if="course">
      <header class="rounded-3xl bg-surface-sky p-6">
        <p class="text-sm font-bold uppercase tracking-wide text-ink-muted">{{ course.subject.title ?? t('learn.untitled') }}</p>
        <h1 class="text-3xl font-bold" data-testid="course-title">{{ course.title ?? t('learn.untitled') }}</h1>
        <p v-if="course.description">{{ course.description }}</p>
      </header>
      <p v-if="!course.modules.length" class="text-ink-muted">{{ t('learn.emptyCourse') }}</p>
      <section v-for="module in course.modules" :key="module.id" class="flex flex-col gap-3 rounded-3xl bg-surface p-5 shadow-sm">
        <h2 class="text-xl font-bold">{{ module.title ?? t('learn.untitled') }}</h2>
        <div v-for="topic in module.topics" :key="topic.id" class="flex flex-col gap-2">
          <h3 class="font-bold text-brand">{{ topic.title ?? t('learn.untitled') }}</h3>
          <p v-if="!topic.lessons.length" class="text-sm text-ink-muted">{{ t('learn.emptyTopic') }}</p>
          <ul class="flex flex-col gap-2">
            <li v-for="lesson in topic.lessons" :key="lesson.id" data-testid="outline-lesson">
              <NuxtLink
                v-if="lesson.title"
                :to="localePath(`/student/lessons/${lesson.id}`)"
                class="flex min-h-12 items-center rounded-2xl bg-surface-violet px-4 font-bold"
              >
                {{ lesson.title }}
              </NuxtLink>
              <div v-else class="flex flex-wrap items-center gap-2 rounded-2xl border-2 border-dashed border-border px-4 py-2" data-testid="lesson-other-language">
                <span class="text-ink-muted">{{ t('learn.notInLanguage', { lang: t(`learn.lang.${locale}`) }) }}</span>
                <NuxtLink
                  v-for="other in otherLocales(lesson)"
                  :key="other"
                  :to="localePath({ path: `/student/lessons/${lesson.id}`, query: { lang: other } })"
                  class="font-bold text-brand underline"
                >
                  {{ t('learn.openIn', { lang: t(`learn.lang.${other}`) }) }}
                </NuxtLink>
              </div>
            </li>
          </ul>
        </div>
      </section>
    </template>
  </section>
</template>
