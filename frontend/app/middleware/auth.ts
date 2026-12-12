// Display-only guard: the backend enforces authorization on every request.
export default defineNuxtRouteMiddleware(async (to) => {
  const { me, refresh } = useSession()
  const localePath = useLocalePath()
  if (!me.value) await refresh()
  const need = to.meta.kind as string | undefined
  if (!me.value || (need && me.value.kind !== need)) {
    return navigateTo(localePath(need === 'STUDENT' ? '/child-login' : '/login'))
  }
})
