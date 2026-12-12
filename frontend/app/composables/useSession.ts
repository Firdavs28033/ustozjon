export interface Me {
  id: string
  kind: 'STUDENT' | 'PARENT' | 'STAFF'
  preferred_locale: 'uz' | 'ru'
  roles: string[]
  display_name: string | null
}

export function useSession() {
  const me = useState<Me | null>('me', () => null)
  const api = useApi()

  async function refresh(): Promise<Me | null> {
    try {
      me.value = await api.get<Me>('/me/')
    } catch {
      me.value = null
    }
    return me.value
  }

  async function logout(): Promise<void> {
    await api.post('/auth/logout/').catch(() => undefined)
    me.value = null
  }

  return { me, refresh, logout }
}
