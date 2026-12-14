<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { Breadcrumbs, Button, call, ErrorMessage, PageHeader, TabButtons } from 'frappe-ui'
import { BarChart, DonutChart, NumberCard, PercentageBarChart } from 'frappe-ui/charts'
import { errorMessage, inr } from '../lib/utils'

type Count = { label: string; count: number }
type Analytics = {
  summary: {
    total_bookings: number
    paid_bookings: number
    paid_value: number
    return_shipments: number
    total_weight: number
  }
  monthly: { key: string; label: string; count: number }[]
  statuses: Count[]
  payments: Count[]
  services: Count[]
  top_routes: { route: string; count: number }[]
}

const months = ref(12)
const data = ref<Analytics | null>(null)
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    data.value = await call('courier.api.get_dashboard_analytics', { months: months.value })
  } catch (e) {
    error.value = errorMessage(e)
  } finally {
    loading.value = false
  }
}
onMounted(load)

const periods = [
  { label: '3 months', value: 3 },
  { label: '6 months', value: 6 },
  { label: '12 months', value: 12 },
]
function setPeriod(v: number | string) {
  months.value = Number(v)
  load()
}

const s = computed(() => data.value?.summary)
const sparkline = computed(() => ({
  type: 'bar' as const,
  data: (data.value?.monthly || []).map(m => m.count),
}))
</script>

<template>
  <PageHeader>
    <Breadcrumbs :items="[{ label: 'Analytics', route: '/analytics' }]" />
    <div class="flex items-center gap-2">
      <TabButtons :model-value="months" :options="periods" @update:model-value="setPeriod" />
      <Button variant="subtle" icon="lucide-refresh-cw" tooltip="Refresh" :loading="loading" @click="load" />
    </div>
  </PageHeader>

  <div class="mx-auto w-full max-w-6xl space-y-5 p-5">
    <div>
      <h1 class="text-2xl font-semibold text-ink-gray-9">Shipment analytics</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Insights based on your actual booking records.</p>
    </div>

    <ErrorMessage v-if="error" :message="error" />

    <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <NumberCard title="Total bookings" :value="s?.total_bookings ?? null" :loading="loading" :sparkline="sparkline" />
      <NumberCard title="Paid booking value" :value="s?.paid_value ?? null" :format="(v: number) => inr(v)" :loading="loading" />
      <NumberCard title="Paid bookings" :value="s?.paid_bookings ?? null" :loading="loading" />
      <NumberCard title="Return shipments" :value="s?.return_shipments ?? null" :loading="loading" />
    </div>

    <div class="h-80 rounded-lg border border-outline-gray-1 bg-surface-elevation-1 p-4">
        <BarChart
      title="Monthly booking trend"
      subtitle="Bookings created per month"
      :data="data?.monthly || []"
      x="label"
      y="count"
      :loading="loading"
      show-data-labels
    />
      </div>

    <div class="grid grid-cols-1 gap-4 lg:grid-cols-2">
      <div class="h-72 rounded-lg border border-outline-gray-1 bg-surface-elevation-1 p-4">
        <DonutChart
        title="Shipment status"
        subtitle="Current booking status"
        :data="data?.statuses || []"
        category="label"
        value="count"
        center-label="Bookings"
        :loading="loading"
      />
      </div>
      <div class="h-72 rounded-lg border border-outline-gray-1 bg-surface-elevation-1 p-4">
        <DonutChart
        title="Payment breakdown"
        subtitle="Payment status of bookings"
        :data="data?.payments || []"
        category="label"
        value="count"
        center-label="Bookings"
        :loading="loading"
      />
      </div>
      <div class="h-72 rounded-lg border border-outline-gray-1 bg-surface-elevation-1 p-4">
        <BarChart
        title="Top routes"
        subtitle="Most frequent origin and destination pairs"
        :data="data?.top_routes || []"
        x="route"
        y="count"
        horizontal
        show-data-labels
        :loading="loading"
      />
      </div>
      <div class="grid grid-cols-1 gap-4">
        <div class="h-36 rounded-lg border border-outline-gray-1 bg-surface-elevation-1 p-4">
          <PercentageBarChart
          title="Service mix"
          subtitle="Bookings by service level"
          :data="data?.services || []"
          category="label"
          value="count"
          :loading="loading"
        />
        </div>
        <NumberCard
          title="Total parcel weight"
          :value="s?.total_weight ?? null"
          suffix=" kg"
          :loading="loading"
        />
      </div>
    </div>
  </div>
</template>
