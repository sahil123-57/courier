<script setup lang="ts">
import { onMounted } from 'vue'
import { FrappeUIProvider } from 'frappe-ui'
import AppShell from './components/AppShell.vue'
import { loadAccount } from './lib/account'

onMounted(loadAccount)
</script>

<template>
  <FrappeUIProvider>
    <AppShell>
      <RouterView />
    </AppShell>
  </FrappeUIProvider>
</template>
