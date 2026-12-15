/** Types and helpers for the Studio CMS API (backend ustozjon/cms). Display logic only; the API enforces rules. */
import type { DocNode } from '@ustozjon/content-renderer'

export type Locale = 'uz' | 'ru'
export const LOCALES: Locale[] = ['uz', 'ru']
export type NodeKind = 'subject' | 'course' | 'module' | 'topic'
export const CHILD_KIND: Record<NodeKind, NodeKind | 'lesson'> = {
  subject: 'course',
  course: 'module',
  module: 'topic',
  topic: 'lesson',
}

export type Labels = Partial<Record<Locale, { title: string; description?: string }>>

export interface LessonSummary {
  id: string
  kind: 'lesson'
  lesson_type: string
  archived: boolean
  locales: Record<Locale, { title: string | null; live: boolean; status: string | null }>
}

export interface TreeNode {
  id: string
  kind: NodeKind
  status: 'DRAFT' | 'PUBLISHED' | 'ARCHIVED'
  translations: Labels
  children?: (TreeNode | LessonSummary)[]
}

export interface Person {
  id: string
  email: string
}

export interface Translation {
  id: string
  locale: Locale
  title: string
  body?: DocNode
  status: 'DRAFT' | 'IN_REVIEW' | 'APPROVED' | 'PUBLISHED' | 'ARCHIVED'
  version_no: number
  is_live: boolean
  outdated: boolean
  is_source: boolean
  edit_revision: number
  ai_assisted: boolean
  author: Person | null
  last_edited_by: Person | null
  reviewer: Person | null
  publisher: Person | null
  review_comment: string
  published_at: string | null
  updated_at: string
  allowed_actions: string[]
  lesson_id?: string
  source?: { id: string; locale: Locale; title: string; body: DocNode } | null
}

export interface LessonDetail {
  id: string
  lesson_type: string
  type_implemented: boolean
  type_deliverable: boolean
  source_locale: Locale
  required_for_completion: boolean
  archived_at: string | null
  latest_version: number
  breadcrumbs: { kind: NodeKind; id: string; translations: Labels }[]
  translations: Translation[]
  live: Partial<Record<Locale, { id: string; version_no: number; title: string; published_at: string }>>
  can_edit: boolean
  can_publish: boolean
  missing_locales: Locale[]
}

export interface History {
  versions: {
    version_no: number
    created_at: string
    created_by: Person | null
    changelog: string
    restored_from: number | null
    translations: Translation[]
  }[]
  transitions: {
    created_at: string
    object_type: string
    action: string
    locale: string
    version_no: number | null
    from_status: string
    to_status: string
    actor: Person | null
    comment: string
  }[]
}

/** Title in the UI locale, or the other language's title marked with its locale (never silently mixed). */
export function labelOf(labels: Labels | undefined, locale: string): { text: string; locale: Locale | null } {
  const mine = labels?.[locale as Locale]?.title
  if (mine) return { text: mine, locale: null }
  for (const other of LOCALES) {
    const title = labels?.[other]?.title
    if (title) return { text: title, locale: other }
  }
  return { text: '', locale: null }
}

export function emptyDoc(): DocNode {
  return { type: 'doc', content: [{ type: 'paragraph' }] }
}

export function studioImageUrl(assetId: string): string {
  return `/api/v1/studio/cms/media/${assetId}/`
}
