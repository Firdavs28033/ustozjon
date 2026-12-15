<script setup lang="ts">
import type { CourseCard } from '~/composables/useLearn'

definePageMeta({ middleware: 'auth', kind: 'STUDENT' })
const { t, locale } = useI18n()
const { me } = useSession()
const api = useApi()
const localePath = useLocalePath()

const courses = ref<CourseCard[]>([])
const loading = ref(true)
const error = ref<string | null>(null)

async function load() {
  loading.value = true
  error.value = null
  try {
    courses.value = (await api.get<{ results: CourseCard[] }>(`/learn/courses/?locale=${locale.value}`)).results
  } catch (e) {
    error.value = problemMessageKey(e)
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(locale, load)

const tones = ['bg-surface-violet', 'bg-surface-sky', 'bg-[#FFF3D6]', 'bg-[#E3F5EC]']
</script>

<template>
  <section class="flex flex-col gap-6" data-testid="student-home">
    <div class="rounded-3xl bg-surface-violet p-6">
      <h1 class="text-3xl font-bold">{{ t('student.welcome', { name: me?.display_name ?? '' }) }}</h1>
      <p>{{ t('learn.pickCourse') }}</p>
    </div>
    <ErrorAlert :message-key="error" />
    <p v-if="loading" class="text-ink-muted">{{ t('learn.loading') }}</p>
    <p v-else-if="!courses.length && !error" class="rounded-3xl bg-surface p-6 text-ink-muted" data-testid="no-courses">{{ t('learn.noCourses') }}</p>
    <ul v-else class="grid gap-4 sm:grid-cols-2" data-testid="course-list">
      <li v-for="(course, i) in courses" :key="course.id">
        <NuxtLink
          :to="localePath(`/student/courses/${course.id}`)"
          class="flex h-full flex-col gap-2 rounded-3xl p-5 shadow-sm transition hover:-translate-y-0.5 focus-visible:-translate-y-0.5"
          :class="tones[i % tones.length]"
          data-testid="course-card"
        >
          <span class="text-sm font-bold uppercase tracking-wide text-ink-muted">{{ course.subject.title ?? t('learn.untitled') }}</span>
          <span class="text-xl font-bold">{{ course.title ?? t('learn.untitled') }}</span>
          <span v-if="course.description" class="text-ink-muted">{{ course.description }}</span>
          <span v-if="course.target_grade" class="text-sm font-bold">{{ t('learn.grade', { n: course.target_grade }) }}</span>
        </NuxtLink>
      </li>
    </ul>
  </section>
</template>
