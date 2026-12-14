<script setup lang="ts">
defineProps<{ title?: string; description?: string }>()
</script>

<template>
  <section class="rounded-lg border border-outline-gray-1 bg-surface-elevation-1">
    <header
      v-if="title || $slots.actions"
      class="flex items-center justify-between gap-3 border-b border-outline-gray-1 px-5 py-3.5"
    >
      <div class="min-w-0">
        <h2 class="text-base font-semibold text-ink-gray-9">{{ title }}</h2>
        <p v-if="description" class="mt-0.5 text-p-sm text-ink-gray-5">{{ description }}</p>
      </div>
      <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
        <slot name="actions" />
      </div>
    </header>
    <div class="p-5"><slot /></div>
  </section>
</template>
