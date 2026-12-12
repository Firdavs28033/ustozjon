<script setup lang="ts">
definePageMeta({ middleware: 'auth', kind: 'PARENT' })

const { t, locale } = useI18n()
const api = useApi()
const localePath = useLocalePath()
const form = reactive({ display_name: '', username: '', pin: '', birth_year: '', grade: '' })
const error = ref<string | null>(null)

async function submit() {
  error.value = null
  try {
    await api.post('/parent/children/', {
      ...form,
      birth_year: Number(form.birth_year),
      grade: Number(form.grade),
      preferred_locale: locale.value,
    })
    await navigateTo(localePath('/parent'))
  } catch (e) {
    error.value = problemMessageKey(e)
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 rounded-3xl bg-surface p-6">
    <h1 class="text-2xl font-bold">{{ t('childForm.title') }}</h1>
    <ErrorAlert :message-key="error" />
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <UiField id="display_name" v-model="form.display_name" :label="t('childForm.displayName')" :hint="t('childForm.displayNameHint')" required />
      <UiField id="username" v-model="form.username" :label="t('childForm.username')" :hint="t('childForm.usernameHint')" autocomplete="off" required />
      <UiField id="pin" v-model="form.pin" :label="t('childForm.pin')" :hint="t('childForm.pinHint')" type="password" inputmode="numeric" autocomplete="new-password" :maxlength="6" required />
      <UiField id="birth_year" v-model="form.birth_year" :label="t('childForm.birthYear')" inputmode="numeric" :maxlength="4" required />
      <UiField id="grade" v-model="form.grade" :label="t('childForm.grade')" inputmode="numeric" :maxlength="2" required />
      <UiButton type="submit">{{ t('childForm.submit') }}</UiButton>
    </form>
  </section>
</template>
