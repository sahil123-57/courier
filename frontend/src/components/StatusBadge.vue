<script setup lang="ts">
import { Badge } from 'frappe-ui'
import { statusTheme } from '../lib/utils'

defineProps<{ status: string; size?: 'sm' | 'md' | 'lg' }>()
</script>

<template>
  <Badge :label="status" ':theme="statusTheme(status)" variant="subtle" :size="size || 'md'" />
</template>
