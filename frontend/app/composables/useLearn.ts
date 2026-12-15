import type { DocNode } from '@ustozjon/content-renderer'

export type Locale = 'uz' | 'ru'
export const LEARN_LOCALES: Locale[] = ['uz', 'ru']

/** A structure label in the requested locale. `title` is null when it has not been translated yet. */
export interface Label {
  id: string
  title: string | null
  description: string
  available_locales: string[]
}

export interface CourseCard extends Label {
  subject: Label
  target_grade: number | null
}

export interface OutlineLesson {
  id: string
  lesson_type: string
  title: string | null
  available_locales: string[]
  required_for_completion: boolean
}

export interface CourseOutline extends Label {
  locale: Locale
  subject: Label
  modules: (Label & { topics: (Label & { lessons: OutlineLesson[] })[] })[]
}

export interface LearnLesson {
  id: string
  lesson_type: string
  locale: Locale
  title: string
  body: DocNode
  version_no: number
  available_locales: Locale[]
  topic: Label
  course_id: string
}

/** Lesson images are served only through the authorized student media endpoint, never from document URLs. */
export function learnImageUrl(assetId: string): string {
  return `/api/v1/learn/media/${encodeURIComponent(assetId)}/`
}

export function isLocale(value: unknown): value is Locale {
  return value === 'uz' || value === 'ru'
}
