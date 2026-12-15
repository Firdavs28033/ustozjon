<script setup lang="ts">
import { NodeViewWrapper, nodeViewProps } from '@tiptap/vue-3'

defineProps(nodeViewProps)
</script>

<template>
  <NodeViewWrapper as="figure" class="uz-figure" :class="{ 'is-selected': selected }">
    <img v-if="node.attrs.asset" :src="studioImageUrl(node.attrs.asset)" :alt="node.attrs.alt" draggable="false">
  </NodeViewWrapper>
</template>
