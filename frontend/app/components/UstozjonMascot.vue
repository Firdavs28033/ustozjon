<script setup lang="ts">
/**
 * Ustozjon mascot (OD-09): original, hand-written SVG + CSS animation. Renderer-independent API: callers pass a
 * `state`; a later Lottie renderer can replace the SVG without changing call sites. Only the states needed by the
 * current scope are drawn (idle, greeting, thinking, celebrating); others fall back to idle.
 * Decorative: hidden from assistive technology. Motion respects prefers-reduced-motion (global CSS rule).
 */
type MascotState =
  | 'idle'
  | 'greeting'
  | 'thinking'
  | 'speaking'
  | 'listening'
  | 'teaching'
  | 'celebrating'
  | 'encouraging'
  | 'resting'

const props = withDefaults(defineProps<{ state?: MascotState; size?: number }>(), { state: 'idle', size: 112 })
const drawn = computed(() => (['idle', 'greeting', 'thinking', 'celebrating'].includes(props.state) ? props.state : 'idle'))
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 120 120"
    aria-hidden="true"
    focusable="false"
    class="uz-mascot"
    :class="`uz-mascot--${drawn}`"
    :data-state="drawn"
  >
    <!-- body: a round, friendly book-buddy -->
    <g class="uz-mascot__body">
      <ellipse cx="60" cy="112" rx="30" ry="5" fill="currentColor" opacity="0.08" />
      <rect x="22" y="30" width="76" height="74" rx="34" fill="var(--uz-color-brand)" />
      <rect x="30" y="40" width="60" height="56" rx="26" fill="var(--uz-color-surface)" />
      <!-- eyes -->
      <g class="uz-mascot__eyes" fill="var(--uz-color-ink)">
        <circle cx="47" cy="62" r="5" />
        <circle cx="73" cy="62" r="5" />
      </g>
      <circle cx="40" cy="74" r="4" fill="var(--uz-color-accent-gold)" opacity="0.5" />
      <circle cx="80" cy="74" r="4" fill="var(--uz-color-accent-gold)" opacity="0.5" />
      <!-- mouth -->
      <path
        v-if="drawn === 'thinking'"
        d="M52 80 h16"
        stroke="var(--uz-color-ink)"
        stroke-width="3"
        stroke-linecap="round"
        fill="none"
      />
      <path v-else d="M50 77 q10 10 20 0" stroke="var(--uz-color-ink)" stroke-width="3" stroke-linecap="round" fill="none" />
      <!-- open book held in front -->
      <path d="M38 92 q11 -6 22 0 q11 -6 22 0 v10 q-11 -6 -22 0 q-11 -6 -22 0 z" fill="var(--uz-color-accent-gold)" />
      <path d="M60 92 v10" stroke="var(--uz-color-brand)" stroke-width="2" />
      <!-- graduation cap -->
      <path d="M30 30 L60 16 L90 30 L60 42 Z" fill="var(--uz-color-ink)" />
      <path d="M86 32 v12" stroke="var(--uz-color-accent-gold)" stroke-width="3" stroke-linecap="round" />
    </g>
    <!-- waving hand for greeting -->
    <g v-if="drawn === 'greeting'" class="uz-mascot__wave">
      <circle cx="101" cy="58" r="8" fill="var(--uz-color-brand)" />
    </g>
    <g v-if="drawn === 'celebrating'" fill="var(--uz-color-accent-gold)">
      <circle cx="16" cy="24" r="3" /><circle cx="104" cy="20" r="3" /><circle cx="10" cy="60" r="2" />
    </g>
  </svg>
</template>

<style scoped>
.uz-mascot { color: var(--uz-color-ink); }
.uz-mascot__body { animation: uz-bob 3.2s ease-in-out infinite; transform-origin: 60px 104px; }
.uz-mascot__eyes { animation: uz-blink 5s infinite; transform-origin: 60px 62px; }
.uz-mascot__wave { animation: uz-wave 1.2s ease-in-out infinite; transform-origin: 96px 70px; }
@keyframes uz-bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(-3px); } }
@keyframes uz-blink { 0%, 94%, 100% { transform: scaleY(1); } 96% { transform: scaleY(0.1); } }
@keyframes uz-wave { 0%, 100% { transform: rotate(0deg); } 50% { transform: rotate(-18deg); } }
</style>
