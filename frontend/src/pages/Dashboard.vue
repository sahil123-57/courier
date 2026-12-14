<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Badge, Breadcrumbs, Button, call, ErrorMessage, FormControl, PageHeader, TabButtons, toast } from 'frappe-ui'
import { List, ListCell, ListHeader, ListHeaderCell, ListRow, ListRows } from 'frappe-ui/list'
import { NumberCard } from 'frappe-ui/charts'
import StatusBadge from '../components/StatusBadge.vue'
import { account } from '../lib/account'
import { Booking, errorMessage, formatDate, isDelivered, isInTransit } from '../lib/utils'

const router = useRouter()
const bookings = ref<Booking[]>([])
const loading = ref(true)
const error = ref('')
const tab = ref('all')
const search = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    bookings.value = await call('courier.api.my_bookings')
  } catch (e) {
    error.value = errorMessage(e)
    toast.error(error.value)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const firstName = computed(() => account.fullName.split(' ')[0])
const inTransit = computed(() => bookings.value.filter(b => isInTransit(b.status)).length)
const delivered = computed(() => bookings.value.filter(b => isDelivered(b.status)).length)
const unpaid = computed(() => bookings.value.filter(b => b.payment_status === 'Unpaid').length)

const tabs = computed(() => [
  { label: `All (${bookings.value.length})`, value: 'all' },
  { label: `In transit (${inTransit.value})`, value: 'transit' },
  { label: `Delivered (${delivered.value})`, value: 'delivered' },
  { label: `Unpaid (${unpaid.value})`, value: 'unpaid' },
])

const rows = computed(() => {
  const q = search.value.trim().toLowerCase()
  return bookings.value.filter(b => {
    if (tab.value === 'transit' && !isInTransit(b.status)) return false
    if (tab.value === 'delivered' && !isDelivered(b.status)) return false
    if (tab.value === 'unpaid' && b.payment_status !== 'Unpaid') return false
    if (!q) return true
    return [b.name, b.recipient_name, b.destination_city].some(v => (v || '').toLowerCase().includes(q))
  })
})

const columns = [
  'minmax(0,1.1fr)',
  'minmax(0,1.5fr)',
  'minmax(0,1.2fr)',
  '7rem',
  '8rem',
  '11rem',
]
</script>

<template>
  <PageHeader>
    <Breadcrumbs :items="[{ label: 'Dashboard', route: '/' }]" />
    <div class="flex items-center gap-2">
      <Button variant="subtle" icon-left="lucide-refresh-cw" :loading="loading" @click="load">Refresh</Button>
      <Button variant="solid" icon-left="lucide-plus" route="/book">New booking</Button>
    </div>
  </PageHeader>

  <div class="mx-auto w-full max-w-6xl space-y-5 p-5">
    <div>
      <h1 class="text-2xl font-semibold text-ink-gray-9">Welcome back, {{ firstName }}</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Manage your bookings and monitor your shipments.</p>
    </div>

    <ErrorMessage v-if="error" :message="error" />

    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <NumberCard title="Total shipments" :value="bookings.length" :loading="loading" />
      <NumberCard title="In transit" :value="inTransit" :loading="loading" />
      <NumberCard title="Delivered" :value="delivered" :loading="loading" />
      <NumberCard title="Awaiting payment" :value="unpaid" :loading="loading" />
    </div>

    <section class="rounded-lg border border-outline-gray-1 bg-surface-elevation-1">
      <header class="flex flex-wrap items-center justify-between gap-3 border-b border-outline-gray-1 px-5 py-3.5">
        <div>
          <h2 class="text-base font-semibold text-ink-gray-9">Recent shipments</h2>
          <p class="mt-0.5 text-p-sm text-ink-gray-5">Your latest courier bookings and their current status.</p>
        </div>
        <div class="w-full sm:w-64">
          <FormControl v-model="search" type="text" placeholder="Search by ID, name or city">
            <template #prefix><span class="lucide-search size-4 text-ink-gray-5" /></template>
          </FormControl>
        </div>
      </header>

      <div class="border-b border-outline-gray-1 px-5 py-2.5">
        <TabButtons v-model="tab" :options="tabs" />
      </div>

      <div v-if="loading && !bookings.length" class="px-5 py-14 text-center text-p-base text-ink-gray-5">
        Loading your shipments…
      </div>

      <div v-else-if="!rows.length" class="flex flex-col items-center gap-2 px-5 py-14 text-center">
        <div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5">
          <span class="lucide-package-open size-6" />
        </div>
        <p class="text-base font-medium text-ink-gray-8">
          {{ bookings.length ? 'No shipments match your filters' : 'No shipments yet' }}
        </p>
        <p class="text-p-sm text-ink-gray-5">
          {{ bookings.length ? 'Try a different filter or search.' : 'Create your first booking to start tracking deliveries.' }}
        </p>
        <Button v-if="!bookings.length" class="mt-2" variant="solid" route="/book">Create booking</Button>
      </div>

      <div v-else class="overflow-x-auto"><List :columns="columns" class="min-w-[820px] px-2 pb-2">
        <ListHeader>
          <ListHeaderCell>Booking</ListHeaderCell>
          <ListHeaderCell>Recipient</ListHeaderCell>
          <ListHeaderCell>Destination</ListHeaderCell>
          <ListHeaderCell>Payment</ListHeaderCell>
          <ListHeaderCell>Status</ListHeaderCell>
          <ListHeaderCell>Actions</ListHeaderCell>
        </ListHeader>
        <ListRows :items="rows" row-key="name" v-slot="{ item, value }">
          <ListRow :value="value">
            <ListCell>
              <div class="min-w-0">
                <router-link
                  :to="`/track/${item.name}`"
                  class="truncate text-base font-medium text-ink-gray-9 hover:underline"
                >{{ item.name }}</router-link>
                <div class="text-p-sm text-ink-gray-5">{{ formatDate(item.creation) }}</div>
              </div>
            </ListCell>
            <ListCell>
              <span class="truncate text-base text-ink-gray-8">{{ item.recipient_name }}</span>
              <Badge v-if="item.is_return" class="ms-2" label="Return" theme="violet" variant="subtle" size="sm" />
            </ListCell>
            <ListCell><span class="truncate text-base text-ink-gray-7">{{ item.destination_city }}</span></ListCell>
            <ListCell>
              <Badge
                :label="item.payment_status"
                :theme="item.payment_status === 'Unpaid' ? 'amber' : item.payment_status === 'Paid' ? 'green' : 'gray'"
                variant="subtle"
              />
            </ListCell>
            <ListCell><StatusBadge :status="item.status" /></ListCell>
            <ListCell class="gap-1">
              <Button variant="ghost" size="sm" icon-left="lucide-map-pin" :route="`/track/${item.name}`">Track</Button>
              <Button
                v-if="item.payment_status === 'Unpaid'"
                variant="subtle"
                size="sm"
                icon-left="lucide-credit-card"
                :route="`/track/${item.name}`"
              >Pay</Button>
              <Button
                v-else
                variant="ghost"
                size="sm"
                icon-left="lucide-printer"
                :route="`/label/${item.name}`"
              >Label</Button>
            </ListCell>
          </ListRow>
        </ListRows>
      </List></div>
    </section>
  </div>
</template>
