<script setup lang="ts">
import { NodeViewWrapper, nodeViewProps } from '@tiptap/vue-3'
import { MathFormula } from '@ustozjon/content-renderer'

const props = defineProps(nodeViewProps)
const display = computed(() => props.node.type.name === 'mathBlock')
</script>

<template>
  <NodeViewWrapper :as="display ? 'div' : 'span'" class="uz-math-node" :class="{ 'is-selected': selected, 'block my-2': display }" :data-latex="node.attrs.latex">
    <MathFormula :latex="node.attrs.latex || ' '" :display="display" />
  </NodeViewWrapper>
</template>
