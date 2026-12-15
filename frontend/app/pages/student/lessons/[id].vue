<script setup lang="ts">
import { ContentRenderer } from '@ustozjon/content-renderer'
import { isLocale, learnImageUrl, type LearnLesson, type Locale } from '~/composables/useLearn'

definePageMeta({ middleware: 'auth', kind: 'STUDENT' })
const { t, locale } = useI18n()
const api = useApi()
const route = useRoute()
const localePath = useLocalePath()

const lesson = ref<LearnLesson | null>(null)
const error = ref<string | null>(null)
const elsewhere = ref<Locale[]>([])

// The interface language is the default; `?lang=` is an explicit, per-lesson choice made by the student.
const contentLocale = computed<Locale>(() => (isLocale(route.query.lang) ? route.query.lang : (locale.value as Locale)))

async function load() {
  error.value = null
  elsewhere.value = []
  lesson.value = null
  try {
    lesson.value = await api.get<LearnLesson>(
      `/learn/lessons/${encodeURIComponent(String(route.params.id))}/?locale=${contentLocale.value}`,
    )
  } catch (e) {
    if (e instanceof ApiError && e.problem.code === 'translation_unavailable') {
      elsewhere.value = (e.problem.available_locales ?? []).filter(isLocale)
    } else {
      error.value = problemMessageKey(e)
    }
  }
}

onMounted(load)
watch(contentLocale, load)

const callouts = computed(() => ({ info: t('learn.callout.info'), tip: t('learn.callout.tip'), warning: t('learn.callout.warning') }))
const otherLocales = computed(() => (lesson.value?.available_locales ?? []).filter((l) => l !== lesson.value?.locale))
</script>

<template>
  <section class="flex flex-col gap-4">
    <NuxtLink
      :to="localePath(lesson ? `/student/courses/${lesson.course_id}` : '/student')"
      class="font-bold text-brand underline"
    >
      {{ t('learn.backToCourse') }}
    </NuxtLink>
    <ErrorAlert :message-key="error" />
    <div v-if="elsewhere.length" class="flex flex-col gap-3 rounded-3xl bg-[#FFF3D6] p-5" role="status" data-testid="lesson-unavailable">
      <p class="font-bold">{{ t('learn.notInLanguage', { lang: t(`learn.lang.${contentLocale}`) }) }}</p>
      <div class="flex flex-wrap gap-2">
        <NuxtLink
          v-for="other in elsewhere"
          :key="other"
          :to="localePath({ path: `/student/lessons/${route.params.id}`, query: { lang: other } })"
          class="flex min-h-11 items-center rounded-2xl bg-surface px-4 font-bold text-brand"
        >
          {{ t('learn.openIn', { lang: t(`learn.lang.${other}`) }) }}
        </NuxtLink>
      </div>
    </div>
    <article v-if="lesson" class="flex flex-col gap-4 rounded-3xl bg-surface p-5 shadow-sm sm:p-8" :lang="lesson.locale" data-testid="lesson">
      <p class="text-sm font-bold uppercase tracking-wide text-ink-muted">{{ lesson.topic.title ?? '' }}</p>
      <h1 class="text-3xl font-bold" data-testid="lesson-title">{{ lesson.title }}</h1>
      <p v-if="lesson.locale !== locale" class="text-sm text-ink-muted" :lang="locale">{{ t('learn.readingIn', { lang: t(`learn.lang.${lesson.locale}`) }) }}</p>
      <ContentRenderer :doc="lesson.body" :image-url="learnImageUrl" :callout-labels="callouts" />
      <div v-if="otherLocales.length" class="flex flex-wrap gap-2 border-t border-border pt-4" :lang="locale">
        <NuxtLink
          v-for="other in otherLocales"
          :key="other"
          :to="localePath({ path: `/student/lessons/${route.params.id}`, query: { lang: other } })"
          class="font-bold text-brand underline"
        >
          {{ t('learn.openIn', { lang: t(`learn.lang.${other}`) }) }}
        </NuxtLink>
      </div>
    </article>
  </section>
</template>
