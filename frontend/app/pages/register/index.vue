<script setup lang="ts">
// Sign-up and sign-in are the same passwordless flow (ADR-0012); a new account is created after verification.
const localePath = useLocalePath()
await navigateTo(localePath('/login'), { replace: true })
</script>

<template>
  <div />
</template>
