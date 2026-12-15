/**
 * Thin client for the Django API. Session cookie + CSRF header; errors are RFC 9457 Problem Details.
 * The browser never holds tokens or secrets.
 */
export interface Problem {
  code: string
  status: number
  errors?: Record<string, string[]>
  /** RFC 9457 extension members, e.g. `path` for an invalid lesson document. */
  path?: string
  reason?: string
}

export class ApiError extends Error {
  constructor(public problem: Problem) {
    super(problem.code)
  }
}

function csrfToken(): string {
  if (import.meta.server) return ''
  const match = document.cookie.match(/(?:^|;\s*)uz_csrftoken=([^;]+)/)
  return match ? decodeURIComponent(match[1]!) : ''
}

export function useApi() {
  // $i18n works in components, plugins and route middleware alike (useI18n only works in setup).
  const { locale } = useNuxtApp().$i18n
  const headers = import.meta.server ? useRequestHeaders(['cookie']) : {}

  async function request<T>(
    method: 'GET' | 'POST' | 'PATCH' | 'DELETE',
    path: string,
    body?: unknown,
  ): Promise<T> {
    if (method !== 'GET' && !csrfToken()) {
      await $fetch('/api/v1/auth/csrf/', { credentials: 'include' })
    }
    try {
      return await $fetch<T>(`/api/v1${path}`, {
        method,
        body: body as Record<string, unknown> | FormData | undefined,
        credentials: 'include',
        headers: { ...headers, 'Accept-Language': locale.value, 'X-CSRFToken': csrfToken() },
      })
    } catch (err: unknown) {
      const data = (err as { data?: Partial<Problem> }).data
      const status = (err as { statusCode?: number }).statusCode ?? 0
      throw new ApiError({
        code: data?.code ?? 'generic',
        status,
        errors: data?.errors,
        path: data?.path,
        reason: data?.reason,
      })
    }
  }

  return {
    get: <T>(path: string) => request<T>('GET', path),
    post: <T>(path: string, body?: unknown) => request<T>('POST', path, body),
    patch: <T>(path: string, body?: unknown) => request<T>('PATCH', path, body),
    del: <T>(path: string) => request<T>('DELETE', path),
    /** Multipart upload (image files). The browser sets the multipart boundary. */
    upload: <T>(path: string, form: FormData) => request<T>('POST', path, form),
  }
}

/** Maps a Problem to a localized message key. Unknown codes fall back to a generic message. */
export function problemMessageKey(error: unknown): string {
  if (error instanceof ApiError) {
    const fieldCode = Object.values(error.problem.errors ?? {}).flat()[0]
    const code = fieldCode && ['weak_pin', 'weak_password'].includes(fieldCode) ? fieldCode : error.problem.code
    return `errors.${code}`
  }
  return 'errors.generic'
}
