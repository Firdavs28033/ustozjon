<script setup lang="ts">
import type { LessonSummary, NodeKind, TreeNode } from '~/composables/useCms'

// One node of the content tree with its children. Siblings can be reordered by drag and drop or, for keyboard and
// touch users, with the up/down buttons.
const props = defineProps<{ node: TreeNode; perms: string[]; depth: number; index: number; siblings: number }>()
const emit = defineEmits<{
  changed: []
  move: [id: string, delta: number]
  addChild: [kind: NodeKind | 'lesson', parentId: string]
  edit: [kind: NodeKind, id: string]
  dragstart: [id: string]
  drop: [targetId: string]
}>()
const { t, locale } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const open = ref(props.depth < 2)
const error = ref<string | null>(null)
const childKind = computed(() => CHILD_KIND[props.node.kind])
const label = computed(() => labelOf(props.node.translations, locale.value))
const canManage = computed(() => props.perms.includes('cms.structure.manage'))
const canPublish = computed(() => props.perms.includes('cms.structure.publish'))
const canEditContent = computed(() => props.perms.includes('cms.content.edit'))
const structureChildren = computed(() => (props.node.children ?? []).filter((c): c is TreeNode => c.kind !== 'lesson'))
const lessons = computed(() => (props.node.children ?? []).filter((c): c is LessonSummary => c.kind === 'lesson'))

async function act(action: string) {
  error.value = null
  try {
    await api.post(`/studio/cms/${props.node.kind}s/${props.node.id}/${action}/`)
    emit('changed')
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}

async function moveChild(id: string, delta: number) {
  const list = props.node.kind === 'topic' ? lessons.value : structureChildren.value
  const ids = list.map((c) => c.id)
  const from = ids.indexOf(id)
  const to = from + delta
  if (from < 0 || to < 0 || to >= ids.length) return
  ids.splice(to, 0, ids.splice(from, 1)[0]!)
  await saveOrder(ids)
}

const dragged = ref<string | null>(null)
async function dropOn(targetId: string) {
  const list = props.node.kind === 'topic' ? lessons.value : structureChildren.value
  const ids = list.map((c) => c.id)
  if (!dragged.value || dragged.value === targetId || !ids.includes(dragged.value)) return
  const from = ids.indexOf(dragged.value)
  ids.splice(from, 1)
  ids.splice(ids.indexOf(targetId), 0, dragged.value)
  dragged.value = null
  await saveOrder(ids)
}

async function saveOrder(ids: string[]) {
  const kind = props.node.kind === 'topic' ? 'lessons' : `${childKind.value}s`
  try {
    await api.post(`/studio/cms/${kind}/reorder/`, { parent: props.node.id, ids })
    emit('changed')
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <li
    class="rounded-2xl border border-border bg-surface"
    :data-testid="`tree-${node.kind}`"
    :data-title="label.text"
    :draggable="canManage"
    @dragstart.stop="emit('dragstart', node.id)"
    @dragover.prevent
    @drop.stop.prevent="emit('drop', node.id)"
  >
    <div class="flex flex-wrap items-center gap-2 p-3">
      <button type="button" class="min-h-11 min-w-11 rounded-xl hover:bg-canvas" :aria-expanded="open" :aria-label="t(open ? 'cms.tree.collapse' : 'cms.tree.expand')" @click="open = !open">
        {{ open ? '▾' : '▸' }}
      </button>
      <span v-if="canManage" class="cursor-grab text-ink-muted" aria-hidden="true">⠿</span>
      <span class="text-sm font-bold uppercase text-ink-muted">{{ t(`kind.${node.kind}`) }}</span>
      <span class="min-w-0 flex-1 font-bold">
        {{ label.text || t('cms.tree.untitled') }}
        <span v-if="label.locale" class="ml-1 rounded-full bg-canvas px-2 text-sm font-normal text-ink-muted">{{ t('cms.tree.onlyIn', { lang: t(`lang.${label.locale}`) }) }}</span>
      </span>
      <StatusBadge :status="node.status" />
      <div class="flex flex-wrap gap-1">
        <template v-if="canManage">
          <button type="button" class="tree-btn" :disabled="index === 0" :aria-label="t('cms.tree.moveUp')" @click="emit('move', node.id, -1)">↑</button>
          <button type="button" class="tree-btn" :disabled="index === siblings - 1" :aria-label="t('cms.tree.moveDown')" @click="emit('move', node.id, 1)">↓</button>
          <button v-if="node.status !== 'ARCHIVED'" type="button" class="tree-btn" :data-testid="`edit-${node.kind}`" @click="emit('edit', node.kind, node.id)">{{ t('cms.actions.edit') }}</button>
        </template>
        <template v-if="canPublish">
          <button v-if="node.status === 'DRAFT'" type="button" class="tree-btn text-success" :data-testid="`publish-${node.kind}`" @click="act('publish')">{{ t('cms.actions.publish') }}</button>
          <button v-if="node.status === 'PUBLISHED'" type="button" class="tree-btn" @click="act('unpublish')">{{ t('cms.actions.unpublish') }}</button>
          <button v-if="node.status !== 'ARCHIVED'" type="button" class="tree-btn text-danger" @click="act('archive')">{{ t('cms.actions.archive') }}</button>
        </template>
        <button v-if="canManage && node.status === 'ARCHIVED'" type="button" class="tree-btn" @click="act('restore')">{{ t('cms.actions.restore') }}</button>
      </div>
    </div>
    <ErrorAlert :message-key="error" />
    <div v-if="open" class="border-t border-border px-3 pb-3" :class="depth > 0 ? 'sm:pl-8' : 'sm:pl-6'">
      <ul v-if="structureChildren.length" class="mt-3 flex flex-col gap-2">
        <TreeRow
          v-for="(child, i) in structureChildren"
          :key="child.id"
          :node="child"
          :perms="perms"
          :depth="depth + 1"
          :index="i"
          :siblings="structureChildren.length"
          @changed="emit('changed')"
          @move="moveChild"
          @add-child="(k, p) => emit('addChild', k, p)"
          @edit="(k, id) => emit('edit', k, id)"
          @dragstart="(id) => (dragged = id)"
          @drop="dropOn"
        />
      </ul>
      <ul v-if="node.kind === 'topic' && lessons.length" class="mt-3 flex flex-col gap-2">
        <li
          v-for="(lesson, i) in lessons"
          :key="lesson.id"
          class="flex flex-wrap items-center gap-2 rounded-xl bg-canvas p-2"
          data-testid="tree-lesson"
          :draggable="canEditContent"
          @dragstart.stop="dragged = lesson.id"
          @dragover.prevent
          @drop.stop.prevent="dropOn(lesson.id)"
        >
          <span class="text-sm font-bold uppercase text-ink-muted">{{ t(`lessonType.${lesson.lesson_type}`) }}</span>
          <NuxtLink :to="localePath(`/lessons/${lesson.id}`)" class="min-w-0 flex-1 font-bold text-brand underline">
            {{ lesson.locales[locale as 'uz' | 'ru']?.title ?? lesson.locales.uz?.title ?? lesson.locales.ru?.title ?? t('cms.tree.untitled') }}
          </NuxtLink>
          <span v-if="lesson.archived" class="text-sm text-ink-muted">{{ t('status.ARCHIVED') }}</span>
          <span v-for="loc in LOCALES" :key="loc" class="flex items-center gap-1 text-sm">
            <span class="font-bold uppercase">{{ loc }}</span>
            <StatusBadge :status="lesson.locales[loc].live ? 'PUBLISHED' : lesson.locales[loc].status" />
          </span>
          <span v-if="canEditContent" class="flex gap-1">
            <button type="button" class="tree-btn" :disabled="i === 0" :aria-label="t('cms.tree.moveUp')" @click="moveChild(lesson.id, -1)">↑</button>
            <button type="button" class="tree-btn" :disabled="i === lessons.length - 1" :aria-label="t('cms.tree.moveDown')" @click="moveChild(lesson.id, 1)">↓</button>
          </span>
        </li>
      </ul>
      <p v-if="!structureChildren.length && !lessons.length" class="mt-3 text-ink-muted">{{ t(`cms.empty.${childKind}`) }}</p>
      <button
        v-if="(childKind === 'lesson' ? canEditContent : canManage) && node.status !== 'ARCHIVED'"
        type="button"
        class="mt-3 min-h-11 rounded-xl border-2 border-dashed border-brand px-4 font-bold text-brand hover:bg-surface-violet"
        :data-testid="`add-${childKind}`"
        @click="emit('addChild', childKind, node.id)"
      >
        + {{ t(`cms.create.${childKind}`) }}
      </button>
    </div>
  </li>
</template>

<style scoped>
.tree-btn {
  min-height: 2.75rem;
  min-width: 2.75rem;
  border-radius: 0.75rem;
  padding: 0 0.75rem;
  font-weight: 700;
  color: var(--uz-color-brand);
}
.tree-btn:hover:not(:disabled) {
  background: var(--uz-color-surface-violet);
}
.tree-btn:disabled {
  opacity: 0.4;
}
</style>
