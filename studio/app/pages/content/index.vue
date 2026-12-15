<script setup lang="ts">
import type { NodeKind, TreeNode } from '~/composables/useCms'

definePageMeta({ layout: 'studio' })
const { t } = useI18n()
const api = useApi()
const tree = ref<TreeNode[]>([])
const perms = ref<string[]>([])
const canManage = computed(() => perms.value.includes('cms.structure.manage'))
const loading = ref(true)
const error = ref<string | null>(null)
const creating = ref<{ kind: NodeKind; parentId: string | null } | null>(null)
const creatingLesson = ref<string | null>(null)
const editing = ref<{ kind: NodeKind; node: Record<string, unknown> } | null>(null)
const dragged = ref<string | null>(null)

async function load() {
  try {
    const data = await api.get<{ results: TreeNode[]; permissions: string[] }>('/studio/cms/tree/')
    tree.value = data.results
    perms.value = data.permissions
    error.value = null
  } catch (e) {
    error.value = problemMessageKey(e)
    if (error.value === 'errors.mfa_required') await navigateTo(useLocalePath()('/mfa'))
  } finally {
    loading.value = false
  }
}
onMounted(load)

function addChild(kind: NodeKind | 'lesson', parentId: string) {
  if (kind === 'lesson') creatingLesson.value = parentId
  else creating.value = { kind, parentId }
}

async function edit(kind: NodeKind, id: string) {
  try {
    editing.value = { kind, node: await api.get<Record<string, unknown>>(`/studio/cms/${kind}s/${id}/`) }
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function moveSubject(id: string, delta: number) {
  const ids = tree.value.map((s) => s.id)
  const from = ids.indexOf(id)
  const to = from + delta
  if (to < 0 || to >= ids.length) return
  ids.splice(to, 0, ids.splice(from, 1)[0]!)
  await api.post('/studio/cms/subjects/reorder/', { ids }).catch((e) => (error.value = problemMessageKey(e)))
  await load()
}

async function dropSubject(targetId: string) {
  if (!dragged.value || dragged.value === targetId) return
  const ids = tree.value.map((s) => s.id)
  if (!ids.includes(dragged.value)) return
  ids.splice(ids.indexOf(dragged.value), 1)
  ids.splice(ids.indexOf(targetId), 0, dragged.value)
  dragged.value = null
  await api.post('/studio/cms/subjects/reorder/', { ids }).catch((e) => (error.value = problemMessageKey(e)))
  await load()
}

async function saved() {
  creating.value = null
  editing.value = null
  await load()
}
</script>

<template>
  <section class="flex flex-col gap-4">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold">{{ t('cms.content.title') }}</h1>
        <p class="text-ink-muted">{{ t('cms.content.hierarchy') }}</p>
      </div>
      <button v-if="canManage" type="button" class="min-h-11 rounded-xl bg-brand px-4 font-bold text-white hover:bg-brand-hover" data-testid="add-subject" @click="creating = { kind: 'subject', parentId: null }">
        + {{ t('cms.create.subject') }}
      </button>
    </div>
    <ErrorAlert :message-key="error" />
    <p v-if="loading" class="text-ink-muted" role="status">{{ t('common.loading') }}</p>
    <div v-else-if="!tree.length" class="rounded-3xl border-2 border-dashed border-border bg-surface p-8 text-center" data-testid="empty-tree">
      <p class="text-lg font-bold">{{ t('cms.empty.title') }}</p>
      <p class="text-ink-muted">{{ t(canManage ? 'cms.empty.subject' : 'cms.empty.askHeadTeacher') }}</p>
    </div>
    <ul v-else class="flex flex-col gap-3">
      <TreeRow
        v-for="(subject, i) in tree"
        :key="subject.id"
        :node="subject"
        :perms="perms"
        :depth="0"
        :index="i"
        :siblings="tree.length"
        @changed="load"
        @move="moveSubject"
        @add-child="addChild"
        @edit="edit"
        @dragstart="(id: string) => (dragged = id)"
        @drop="dropSubject"
      />
    </ul>
    <NodeForm v-if="creating" :kind="creating.kind" :parent-id="creating.parentId" @saved="saved" @close="creating = null" />
    <NodeForm v-if="editing" :key="String(editing.node.id)" :kind="editing.kind" :node="editing.node as never" @saved="saved" @close="editing = null">
      <TopicPrerequisites v-if="editing.kind === 'topic'" :topic="editing.node as never" :tree="tree" />
    </NodeForm>
    <LessonCreateForm v-if="creatingLesson" :topic-id="creatingLesson" @close="creatingLesson = null" />
  </section>
</template>
