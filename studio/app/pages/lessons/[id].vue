<script setup lang="ts">
import type { DocNode } from '@ustozjon/content-renderer'
import type { LessonDetail, Locale, Translation } from '~/composables/useCms'

definePageMeta({ layout: 'studio' })
const { t, locale } = useI18n()
const route = useRoute()
const api = useApi()
const localePath = useLocalePath()
const { date } = useFormat()
const lessonId = computed(() => String(route.params.id))

const lesson = ref<LessonDetail | null>(null)
const tab = ref<'edit' | 'preview' | 'history'>('edit')
const active = ref<Locale>('uz')
const current = ref<Translation | null>(null)
const draftTitle = ref('')
const draftBody = ref<DocNode>(emptyDoc())
const dirty = ref(false)
const saving = ref(false)
const message = ref<string | null>(null)
const error = ref<string | null>(null)
const errorPath = ref<string | null>(null)
const comment = ref('')
const newTitle = ref('')
const previews = ref<Partial<Record<Locale, Translation>>>({})

async function loadLesson(keepLocale = true) {
  try {
    lesson.value = await api.get<LessonDetail>(`/studio/cms/lessons/${lessonId.value}/`)
    if (!keepLocale || !lesson.value.translations.some((tr) => tr.locale === active.value)) {
      active.value = lesson.value.translations.some((tr) => tr.locale === locale.value) ? (locale.value as Locale) : lesson.value.source_locale
    }
    await loadTranslation()
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.mfa_required') await navigateTo(localePath('/mfa'))
  }
}

let loadSeq = 0
async function loadTranslation() {
  // Workflow buttons act on `current`; clear it first so a fast tab switch can never act on the previous language,
  // and drop responses that arrive after a newer request.
  const seq = ++loadSeq
  const wanted = active.value
  const row = lesson.value?.translations.find((tr) => tr.locale === wanted)
  if (current.value?.locale !== wanted) current.value = null
  const loaded = row ? await api.get<Translation>(`/studio/cms/translations/${row.id}/`) : null
  if (seq !== loadSeq) return
  current.value = loaded
  draftTitle.value = current.value?.title ?? ''
  draftBody.value = current.value?.body ?? emptyDoc()
  dirty.value = false
}

onMounted(() => loadLesson(false))
watch(active, () => {
  error.value = null
  message.value = null
  loadTranslation()
})

const editable = computed(() => !!current.value?.allowed_actions.includes('edit'))
const workflowActions = computed(() => (current.value?.allowed_actions ?? []).filter((a) => a !== 'edit'))
const hasLiveRevision = computed(() => !!lesson.value && Object.keys(lesson.value.live).length > 0)
const canStartVersion = computed(
  () => !!lesson.value?.can_edit && lesson.value.translations.some((tr) => tr.published_at) && !lesson.value.archived_at,
)

function fail(e: unknown) {
  error.value = problemMessageKey(e)
  errorPath.value = e instanceof ApiError ? (e.problem.path ?? null) : null
}

async function save() {
  if (!current.value) return
  saving.value = true
  error.value = null
  errorPath.value = null
  try {
    // Unsaved edits stay in the editor if this fails, so nothing is lost (design package 05 acceptance).
    current.value = await api.patch<Translation>(`/studio/cms/translations/${current.value.id}/`, {
      title: draftTitle.value,
      body: draftBody.value,
      revision: current.value.edit_revision,
    })
    current.value = await api.get<Translation>(`/studio/cms/translations/${current.value.id}/`)
    dirty.value = false
    message.value = 'lesson.saved'
    await refreshSummary()
  } catch (e) {
    fail(e)
  } finally {
    saving.value = false
  }
}

async function refreshSummary() {
  lesson.value = await api.get<LessonDetail>(`/studio/cms/lessons/${lessonId.value}/`)
}

async function act(action: string) {
  if (!current.value) return
  if (dirty.value && action === 'submit') await save()
  if (error.value) return
  error.value = null
  message.value = null
  try {
    await api.post(`/studio/cms/translations/${current.value.id}/${action.replace('_', '-')}/`, { comment: comment.value })
    comment.value = ''
    message.value = `lesson.done.${action}`
    await loadLesson()
  } catch (e) {
    fail(e)
  }
}

async function addTranslation(loc: Locale) {
  error.value = null
  try {
    const source = lesson.value?.translations.find((tr) => tr.is_source)
    await api.post(`/studio/cms/lessons/${lessonId.value}/translations/`, { locale: loc, title: newTitle.value || source?.title || '', body: emptyDoc() })
    newTitle.value = ''
    active.value = loc
    await loadLesson()
  } catch (e) {
    fail(e)
  }
}

async function newVersion() {
  error.value = null
  try {
    await api.post(`/studio/cms/lessons/${lessonId.value}/new-version/`, { changelog: '' })
    message.value = 'lesson.done.new_version'
    await loadLesson()
  } catch (e) {
    fail(e)
  }
}

async function lessonAction(action: 'archive' | 'unarchive') {
  try {
    await api.post(`/studio/cms/lessons/${lessonId.value}/${action}/`, {})
    await loadLesson()
  } catch (e) {
    fail(e)
  }
}

async function openPreview() {
  tab.value = 'preview'
  const result: Partial<Record<Locale, Translation>> = {}
  for (const tr of lesson.value?.translations ?? []) {
    result[tr.locale] = await api.get<Translation>(`/studio/cms/translations/${tr.id}/`)
  }
  if (current.value && dirty.value) result[current.value.locale] = { ...current.value, title: draftTitle.value, body: draftBody.value }
  previews.value = result
}

function onBodyChange(doc: DocNode) {
  draftBody.value = doc
  // Only real edits count: the editor may emit a normalized copy of the stored document.
  dirty.value = JSON.stringify(doc) !== JSON.stringify(current.value?.body ?? null) || draftTitle.value !== current.value?.title
}

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (dirty.value) e.preventDefault()
}
onMounted(() => window.addEventListener('beforeunload', onBeforeUnload))
onBeforeUnmount(() => window.removeEventListener('beforeunload', onBeforeUnload))
</script>

<template>
  <section v-if="lesson" class="flex flex-col gap-4">
    <nav :aria-label="t('lesson.breadcrumbs')" class="text-sm text-ink-muted">
      <NuxtLink :to="localePath('/content')" class="underline">{{ t('nav.content') }}</NuxtLink>
      <template v-for="b in lesson.breadcrumbs" :key="b.id"><span aria-hidden="true" class="px-1">›</span>{{ labelOf(b.translations, locale).text }}</template>
    </nav>
    <div class="flex flex-wrap items-start justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold" data-testid="lesson-heading">{{ current?.title || t('cms.tree.untitled') }}</h1>
        <p class="text-ink-muted">
          {{ t(`lessonType.${lesson.lesson_type}`) }} · {{ t('lesson.version', { n: lesson.latest_version }) }} ·
          {{ t('lesson.sourceLanguage', { lang: t(`lang.${lesson.source_locale}`) }) }}
        </p>
      </div>
      <div class="flex flex-wrap gap-2">
        <button v-if="canStartVersion" type="button" class="action-btn" data-testid="new-version" @click="newVersion">{{ t('lesson.newVersion') }}</button>
        <button v-if="lesson.can_publish && !lesson.archived_at" type="button" class="action-btn text-danger" @click="lessonAction('archive')">{{ t('cms.actions.archive') }}</button>
        <button v-if="lesson.can_publish && lesson.archived_at" type="button" class="action-btn" @click="lessonAction('unarchive')">{{ t('cms.actions.restore') }}</button>
      </div>
    </div>

    <p v-if="!lesson.type_implemented" class="rounded-2xl bg-[#FFF3D6] p-4 font-bold" role="note">{{ t('lesson.placeholderNote') }}</p>
    <p v-if="lesson.archived_at" class="rounded-2xl bg-[#EEEDF2] p-4 font-bold" role="note">{{ t('lesson.archivedNote') }}</p>
    <p class="text-sm text-ink-muted">
      <template v-for="loc in LOCALES" :key="loc">
        <span class="mr-3">{{ t(`lang.${loc}`) }}: {{ lesson.live[loc] ? t('lesson.liveVersion', { n: lesson.live[loc]!.version_no, date: date(lesson.live[loc]!.published_at) }) : t('lesson.notLive') }}</span>
      </template>
    </p>

    <div role="tablist" class="flex gap-2 border-b border-border" :aria-label="t('lesson.views')">
      <button v-for="v in (['edit', 'preview', 'history'] as const)" :key="v" type="button" role="tab" :aria-selected="tab === v" class="min-h-11 rounded-t-xl px-4 font-bold" :class="tab === v ? 'bg-surface text-brand' : 'text-ink-muted'" :data-testid="`tab-${v}`" @click="v === 'preview' ? openPreview() : (tab = v)">
        {{ t(`lesson.tab.${v}`) }}
      </button>
    </div>

    <ErrorAlert :message-key="error" />
    <p v-if="errorPath" class="text-sm text-danger">{{ t('lesson.errorAt', { path: errorPath }) }}</p>
    <p v-if="message" role="status" class="rounded-xl bg-[#E3F5EC] p-3 font-bold text-success">{{ t(message) }}</p>

    <template v-if="tab === 'edit'">
      <div role="tablist" class="flex flex-wrap gap-2" :aria-label="t('lesson.languages')">
        <button v-for="loc in LOCALES" :key="loc" type="button" role="tab" :aria-selected="active === loc" class="flex min-h-11 items-center gap-2 rounded-full border-2 px-4 font-bold" :class="active === loc ? 'border-brand bg-surface-violet text-brand' : 'border-border bg-surface'" :data-testid="`locale-tab-${loc}`" @click="active = loc">
          {{ t(`lang.${loc}`) }}
          <StatusBadge v-if="lesson.translations.find((tr) => tr.locale === loc)" :status="lesson.translations.find((tr) => tr.locale === loc)!.status" :outdated="lesson.translations.find((tr) => tr.locale === loc)!.outdated" />
          <span v-else class="text-sm text-ink-muted">{{ t('lesson.missing') }}</span>
        </button>
      </div>

      <p v-if="!current && lesson.translations.some((tr) => tr.locale === active)" class="text-ink-muted" role="status">{{ t('common.loading') }}</p>
      <div v-else-if="!current" class="flex flex-col gap-3 rounded-3xl border-2 border-dashed border-border bg-surface p-6">
        <p class="font-bold">{{ t('lesson.noTranslation', { lang: t(`lang.${active}`) }) }}</p>
        <template v-if="lesson.can_edit">
          <UiField id="new-translation-title" v-model="newTitle" :label="t('cms.form.title')" :maxlength="200" />
          <button type="button" class="action-btn self-start bg-brand text-white" data-testid="add-translation" @click="addTranslation(active)">{{ t('lesson.addTranslation', { lang: t(`lang.${active}`) }) }}</button>
        </template>
      </div>

      <div v-else class="grid gap-4" :class="current.source ? 'xl:grid-cols-2' : ''">
        <section v-if="current.source" class="flex flex-col gap-2 rounded-3xl bg-canvas p-4" :aria-label="t('lesson.sourceText')">
          <h2 class="font-bold">{{ t('lesson.sourceTextIn', { lang: t(`lang.${current.source.locale}`) }) }}</h2>
          <LessonPreview :title="current.source.title" :body="current.source.body" :locale="current.source.locale" />
        </section>
        <section class="flex flex-col gap-3">
          <p v-if="current.outdated" class="rounded-2xl border-2 border-danger bg-surface p-3 font-bold text-danger" role="alert" data-testid="outdated-warning">{{ t('lesson.outdated') }}</p>
          <p v-if="current.review_comment" class="rounded-2xl bg-surface-sky p-3"><strong>{{ t('lesson.reviewComment') }}</strong> {{ current.review_comment }}</p>
          <p v-if="current.ai_assisted" class="rounded-2xl bg-[#FFF3D6] p-3 font-bold">{{ t('cms.aiAssisted') }}</p>
          <UiField id="translation-title" v-model="draftTitle" :label="t('lesson.titleLabel', { lang: t(`lang.${active}`) })" :maxlength="200" @update:model-value="dirty = true" />
          <ClientOnly>
            <RichEditor :key="current.id" :model-value="draftBody" :editable="editable" :label="t('lesson.bodyLabel', { lang: t(`lang.${active}`) })" @update:model-value="onBodyChange" />
          </ClientOnly>
          <p class="text-sm text-ink-muted">
            {{ t('lesson.meta', { author: current.author?.email ?? '', editor: current.last_edited_by?.email ?? '' }) }}
            <span v-if="current.reviewer">· {{ t('lesson.reviewedBy', { email: current.reviewer.email }) }}</span>
          </p>
          <div class="flex flex-wrap items-center gap-2">
            <button v-if="editable" type="button" class="action-btn bg-brand text-white" :disabled="saving" data-testid="save" @click="save">{{ t('cms.actions.save') }}</button>
            <span v-if="dirty" class="text-sm font-bold text-[#805200]" role="status">{{ t('lesson.unsaved') }}</span>
          </div>
          <div v-if="workflowActions.length" class="flex flex-col gap-2 rounded-2xl border border-border bg-surface p-4">
            <h2 class="font-bold">{{ t('lesson.workflow') }}</h2>
            <div v-if="workflowActions.includes('request_changes')" class="flex flex-col gap-1">
              <label for="review-comment" class="font-bold">{{ t('lesson.comment') }}</label>
              <textarea id="review-comment" v-model="comment" rows="2" maxlength="1000" class="rounded-xl border-2 border-border-control bg-surface px-3 py-2" />
            </div>
            <div class="flex flex-wrap gap-2">
              <button v-for="a in workflowActions" :key="a" type="button" class="action-btn" :class="a === 'publish' || a === 'approve' ? 'bg-brand text-white' : ''" :data-testid="`action-${a}`" @click="act(a)">
                {{ t(`workflow.${a}`) }}
              </button>
            </div>
          </div>
        </section>
      </div>
    </template>

    <div v-else-if="tab === 'preview'" class="grid gap-4 lg:grid-cols-2" data-testid="preview-panel">
      <section v-for="loc in LOCALES" :key="loc" class="flex flex-col gap-2">
        <h2 class="font-bold">{{ t('lesson.previewIn', { lang: t(`lang.${loc}`) }) }}</h2>
        <LessonPreview v-if="previews[loc]" :title="previews[loc]!.title" :body="previews[loc]!.body" :locale="loc" />
        <p v-else class="rounded-2xl bg-surface p-4 text-ink-muted">{{ t('lesson.noTranslation', { lang: t(`lang.${loc}`) }) }}</p>
      </section>
      <p class="text-sm text-ink-muted lg:col-span-2">{{ t('lesson.previewNote') }}</p>
    </div>

    <LessonHistory v-else :lesson-id="lesson.id" :current="current" :can-edit="lesson.can_edit" @changed="loadLesson" />
    <span v-if="hasLiveRevision" class="sr-only">{{ t('lesson.hasLive') }}</span>
  </section>
  <ErrorAlert v-else :message-key="error" />
</template>

<style scoped>
.action-btn {
  min-height: 2.75rem;
  border-radius: 0.75rem;
  padding: 0 1rem;
  font-weight: 700;
  border: 2px solid var(--uz-color-brand);
  color: var(--uz-color-brand);
}
.action-btn.bg-brand {
  color: #fff;
}
.action-btn:disabled {
  opacity: 0.5;
}
</style>
