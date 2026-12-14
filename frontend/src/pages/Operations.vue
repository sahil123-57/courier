<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Alert, Breadcrumbs, Button, call, dialog, ErrorMessage, FormControl, PageHeader, toast } from 'frappe-ui'
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from 'frappe-ui/list'
import StatusBadge from '../components/StatusBadge.vue'
import { account } from '../lib/account'
import { errorMessage } from '../lib/utils'

type Row = { name: string; owner: string; origin_city: string; destination_city: string; recipient_name: string; status: string; payment_status: string; is_return: number }
const rows = ref<Row[]>([])
const loading = ref(true)
const error = ref('')
const search = ref('')

const FAILABLE = ['Out for Delivery', 'Return Out for Delivery']
const HOLDABLE = ['In at Origin Hub', 'In at Destination Hub', 'Return In at Pickup Hub', 'Return In at Drop Hub']
const RESUMABLE = ['Delivery Failed', 'On Hold']

async function load() {
  loading.value = true
  error.value = ''
  try {
    rows.value = await call('courier.api.ops_bookings', { in_flight: 1 })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const filtered = computed(() => {
  const q = search.value.trim().toLowerCase()
  return rows.value.filter(r => !q || [r.name, r.recipient_name, r.origin_city, r.destination_city, r.status].some(v => (v || '').toLowerCase().includes(q)))
})

const columns = ['minmax(0,1fr)', 'minmax(0,1.3fr)', 'minmax(0,1.3fr)', '10rem', '9rem']

function act(row: Row, action: 'fail_delivery' | 'hold' | 'resume') {
  const labels = { fail_delivery: 'Mark delivery failed', hold: 'Put on hold', resume: 'Resume' }
  dialog.confirm({
    title: `${labels[action]}?`,
    message: `${row.name} is currently "${row.status}".`,
    confirmLabel: labels[action],
    onConfirm: async () => {
      try {
        await call('courier.api.ops_action', { name: row.name, action, reason: 'Updated by operations' })
        toast.success(`${row.name} updated`)
        await load()
      } catch (e) {
        toast.error(errorMessage(e))
        throw e
      }
    },
  })
}
</script>

<template>
  <PageHeader>
    <Breadcrumbs :items="[{ label: 'Operations', route: '/ops' }]" />
    <Button variant="subtle" icon-left="lucide-refresh-cw" :loading="loading" @click="load">Refresh</Button>
  </PageHeader>

  <div class="mx-auto w-full max-w-6xl space-y-5 p-5">
    <div>
      <h1 class="text-2xl font-semibold text-ink-gray-9">In-flight parcels</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Every parcel that is on its way, with tools for failed deliveries and stuck parcels.</p>
    </div>

    <Alert v-if="account.loaded && !account.isManager" theme="red" title="Operations only" description="You need the Courier Manager role to view this page." />

    <template v-else>
      <ErrorMessage v-if="error" :message="error" />
      <section class="rounded-lg border border-outline-gray-1 bg-surface-elevation-1">
        <header class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-5 py-3.5">
          <h2 class="text-base font-semibold text-ink-gray-9">{{ filtered.length }} parcels</h2>
          <div class="w-full sm:w-64">
            <FormControl v-model="search" type="text" placeholder="Search parcels">
              <template #prefix><span class="lucide-search size-4 text-ink-gray-5" /></template>
            </FormControl>
          </div>
        </header>

        <div v-if="loading && !rows.length" class="px-5 py-14 text-center text-p-base text-ink-gray-5">Loading parcels…</div>
        <div v-else-if="!filtered.length" class="px-5 py-14 text-center text-p-base text-ink-gray-5">No parcels in flight.</div>

        <div v-else class="overflow-x-auto">
          <List :columns="columns" class="min-w-[800px] px-2 pb-2">
            <ListHeader>
              <ListHeaderCell>Booking</ListHeaderCell>
              <ListHeaderCell>Route</ListHeaderCell>
              <ListHeaderCell>Recipient</ListHeaderCell>
              <ListHeaderCell>Status</ListHeaderCell>
              <ListHeaderCell>Action</ListHeaderCell>
            </ListHeader>
            <ListRows :items="filtered" row-key="name" v-slot="{ item, value }">
              <ListRow :value="value">
                <ListCell><router-link :to="`/track/${item.name}`" class="text-base font-medium text-ink-gray-9 hover:underline">{{ item.name }}</router-link></ListCell>
                <ListCell><span class="truncate text-base text-ink-gray-7">{{ item.origin_city }} → {{ item.destination_city }}</span></ListCell>
                <ListCell><span class="truncate text-base text-ink-gray-8">{{ item.recipient_name }}</span></ListCell>
                <ListCell><StatusBadge :status="item.status" /></ListCell>
                <ListCell>
                  <Button v-if="FAILABLE.includes(item.status)" size="sm" variant="subtle" theme="red" @click="act(item, 'fail_delivery')">Failed</Button>
                  <Button v-else-if="HOLDABLE.includes(item.status)" size="sm" variant="subtle" @click="act(item, 'hold')">Hold</Button>
                  <Button v-else-if="RESUMABLE.includes(item.status)" size="sm" variant="solid" @click="act(item, 'resume')">Resume</Button>
                </ListCell>
              </ListRow>
            </ListRows>
          </List>
        </div>
      </section>
    </template>
  </div>
</template>
