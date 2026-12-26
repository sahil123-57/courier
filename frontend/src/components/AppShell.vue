<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import {
  Avatar,
  Button,
  DesktopShell,
  Sidebar,
  SidebarCard,
  SidebarCollapseToggle,
  SidebarHeader,
  SidebarItem,
  SidebarLabel,
  useColorScheme,
} from 'frappe-ui'
import { account, logout } from '../lib/account'

const route = useRoute()
const collapsed = ref<boolean | null>(null)
const { resolvedColorScheme, setColorScheme } = useColorScheme()
const isDark = computed(() => resolvedColorScheme.value === 'dark')
const toggleTheme = () => setColorScheme(isDark.value ? 'light' : 'dark')

function openDesk() {
  window.location.href = '/app/booking'
}

const section = computed(() => route.path.split('/')[1] || 'home')

const nav = computed(() => {
  const items = [
    { label: 'Dashboard', icon: 'lucide-layout-dashboard', route: '/', key: ['home', 'track', 'label'] },
    { label: 'New booking', icon: 'lucide-package-plus', route: '/book', key: ['book'] },
    { label: 'Analytics', icon: 'lucide-chart-no-axes-combined', route: '/analytics', key: ['analytics'] },
  ]
  const work = []
  if (account.isAgent || account.isManager)
    work.push({ label: 'Scanner', icon: 'lucide-scan-line', route: '/scan', key: ['scan'] })
  if (account.isAgent)
    work.push({ label: 'My route', icon: 'lucide-route', route: '/route', key: ['route'] })
  if (account.isManager)
    work.push({ label: 'Operations', icon: 'lucide-truck', route: '/ops', key: ['ops'] })
  return { items, work }
})
</script>

<template>
  <DesktopShell>
    <template #sidebar>
      <Sidebar v-model:collapsed="collapsed">
        <SidebarHeader title="CourierFlow" subtitle="Logistics platform">
          <template #prefix>
            <div class="flex size-full items-center justify-center bg-[#171717] text-white">
              <span class="lucide-package size-4" />
            </div>
          </template>
        </SidebarHeader>

        <div class="flex-1 overflow-y-auto">
          <SidebarLabel>Workspace</SidebarLabel>
          <SidebarItem
            v-for="item in nav.items"
            :key="item.route"
            :label="item.label"
            :icon="item.icon"
            :route="item.route"
            :active="item.key.includes(section)"
          />
          <template v-if="nav.work.length">
            <SidebarLabel>Operations</SidebarLabel>
            <SidebarItem
              v-for="item in nav.work"
              :key="item.route"
              :label="item.label"
              :icon="item.icon"
              :route="item.route"
              :active="item.key.includes(section)"
            />
            <SidebarItem
              v-if="account.isManager"
              label="Open Desk"
              icon="lucide-external-link"
              @click="openDesk"
            />
          </template>
        </div>

        <SidebarCard
          v-if="collapsed !== true"
          class="hidden sm:block"
          title="Need help?"
          description="Contact your courier operations team."
          theme="blue"
        />

        <SidebarItem :label="isDark ? 'Light mode' : 'Dark mode'" @click="toggleTheme">
          <template #prefix>
            <span :class="isDark ? 'lucide-sun' : 'lucide-moon'" class="size-4 text-ink-gray-6" />
          </template>
        </SidebarItem>

        <SidebarItem :label="account.fullName">
          <template #prefix>
            <Avatar :label="account.fullName" :image="account.image || undefined" size="sm" />
          </template>
          <template #suffix>
            <Button variant="ghost" icon="lucide-log-out" tooltip="Sign out" @click.stop="logout" />
          </template>
        </SidebarItem>
        <SidebarCollapseToggle />
      </Sidebar>
    </template>

    <slot />
  </DesktopShell>
</template>
