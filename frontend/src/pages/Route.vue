<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Alert, Breadcrumbs, Button, call, ErrorMessage, PageHeader, toast } from 'frappe-ui'
import SectionCard from '../components/SectionCard.vue'
import { account } from '../lib/account'
import { errorMessage } from '../lib/utils'

type Stop = { order: number; booking: string; recipient: string; phone: string; address: string; city: string; km: number; lat: number | null }
const route = ref<{ hub: string; stops: Stop[]; total_km: number; maps_url: string | null } | null>(null)
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    route.value = await call('courier.api.my_route')
  } catch (e) {
    error.value = errorMessage(e)
    toast.error(error.value)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const allowed = computed(() => account.isAgent)
</script>

<template>
  <PageHeader>
    <Breadcrumbs :items="[{ label: 'My route', route: '/route' }]" />
    <div class="flex items-center gap-2">
      <Button variant="subtle" icon-left="lucide-refresh-cw" :loading="loading" @click="load">Refresh</Button>
      <Button v-if="route?.maps_url" variant="solid" icon-left="lucide-navigation" :link="route.maps_url">Open in Maps</Button>
    </div>
  </PageHeader>

  <div class="mx-auto w-full max-w-2xl space-y-5 p-5">
    <div>
      <h1 class="text-2xl font-semibold text-ink-gray-9">Today's route</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">
        Parcels out for delivery from your hub, ordered so each stop is the nearest one left.
      </p>
    </div>

    <Alert v-if="account.loaded && !allowed" theme="red" title="Agents only" description="Your account is not set up as a delivery agent." />

    <template v-else>
      <ErrorMessage v-if="error" :message="error" />

      <div v-if="route" class="grid grid-cols-3 gap-3">
        <div class="rounded-5 border border-outline-gray-1 bg-surface-elevation-1 p-4">
          <p class="text-p-sm text-ink-gray-5">Hub</p>
          <p class="mt-1 truncate text-base font-semibold text-ink-gray-9">{{ route.hub }}</p>
        </div>
        <div class="rounded-5 border border-outline-gray-1 bg-surface-elevation-1 p-4">
          <p class="text-p-sm text-ink-gray-5">Stops</p>
          <p class="mt-1 text-base font-semibold text-ink-gray-9">{{ route.stops.length }}</p>
        </div>
        <div class="rounded-5 border border-outline-gray-1 bg-surface-elevation-1 p-4">
          <p class="text-p-sm text-ink-gray-5">Distance</p>
          <p class="mt-1 text-base font-semibold text-ink-gray-9">{{ route.total_km }} km</p>
        </div>
      </div>

      <div v-if="loading && !route" class="py-12 text-center text-p-base text-ink-gray-5">Planning your route…</div>

      <div v-else-if="route && !route.stops.length" class="flex flex-col items-center gap-2 py-12 text-center">
        <div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5"><span class="lucide-check-check size-6" /></div>
        <p class="text-base font-medium text-ink-gray-8">Nothing to deliver right now</p>
        <p class="text-p-sm text-ink-gray-5">Parcels appear here after they are scanned out for delivery.</p>
      </div>

      <SectionCard v-else-if="route" title="Stops">
        <ol class="divide-y divide-outline-gray-1">
          <li v-for="s in route.stops" :key="s.booking" class="flex gap-3 py-3 first:pt-0 last:pb-0">
            <span class="flex size-7 shrink-0 items-center justify-center rounded-full bg-[#171717] text-p-sm font-semibold text-white">{{ s.order }}</span>
            <div class="min-w-0 flex-1">
              <div class="flex items-start justify-between gap-2">
                <p class="text-base font-medium text-ink-gray-9">{{ s.recipient }}</p>
                <span v-if="s.km" class="shrink-0 text-p-sm text-ink-gray-5">+{{ s.km }} km</span>
              </div>
              <p class="text-p-base text-ink-gray-7">{{ s.address }}, {{ s.city }}</p>
              <p class="mt-0.5 text-p-sm text-ink-gray-5">{{ s.booking }}</p>
              <Button v-if="s.phone" class="mt-1.5" size="sm" variant="subtle" icon-left="lucide-phone" :link="`tel:${s.phone}`">{{ s.phone }}</Button>
            </div>
          </li>
        </ol>
        <p class="mt-4 text-p-sm text-ink-gray-5">
          Stops are ordered by distance between cities. Stops in the same city are grouped, so use the address for the final turns.
        </p>
      </SectionCard>
    </template>
  </div>
</template>
