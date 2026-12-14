<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Alert, Breadcrumbs, Button, call, dialog, ErrorMessage, PageHeader, Progress, toast } from 'frappe-ui'
import SectionCard from '../components/SectionCard.vue'
import { openCheckout, syncPayment } from '../lib/pay'
import StatusBadge from '../components/StatusBadge.vue'
import {
  errorMessage,
  formatDateTime,
  FORWARD_FLOW,
  isReturnStatus,
  RETURN_FLOW,
} from '../lib/utils'

const props = defineProps<{ name: string }>()
const router = useRouter()

type ScanEvent = { status: string; hub?: string; creation: string }
const info = ref<{ booking: string; status: string; events: ScanEvent[] } | null>(null)
const error = ref('')
let timer: ReturnType<typeof setInterval> | null = null

async function load() {
  try {
    info.value = await call('courier.api.track_booking', { name: props.name })
    error.value = ''
  } catch (e) {
    error.value = errorMessage(e)
  }
}

onMounted(() => {
  load()
  timer = setInterval(load, 8000)
})
onBeforeUnmount(() => timer && clearInterval(timer))

const status = computed(() => info.value?.status || '')
const flow = computed(() => (isReturnStatus(status.value) ? RETURN_FLOW : FORWARD_FLOW))
const doneStatuses = computed(() => new Set((info.value?.events || []).map(e => e.status)))

// Completed scans first, then the steps that are still ahead
const steps = computed(() => {
  const events = info.value?.events || []
  const done = events.map(e => ({ title: e.status, hub: e.hub, when: e.creation, state: 'done' as const }))
  const remaining = flow.value
    .filter(s => !doneStatuses.value.has(s))
    .filter(s => !['Delivery Failed', 'On Hold'].includes(status.value))
    .map(s => ({ title: s, hub: '', when: '', state: 'todo' as const }))
  if (!done.length && status.value === 'Unpaid') return remaining
  return [...done, ...remaining]
})

const progress = computed(() => {
  const i = flow.value.indexOf(status.value)
  return i < 0 ? 0 : Math.round((i / (flow.value.length - 1)) * 100)
})

const paying = ref(false)

async function payNow() {
  paying.value = true
  try {
    const c: any = await call('courier.api.resume_payment', { booking: props.name })
    const opened = await openCheckout(
      c,
      () => {
        toast.success('Payment received')
        load()
      },
      () => load(),
    )
    if (!opened) toast.info('Razorpay is not set up on this site. Use the test payment on the booking page.')
  } catch (e) {
    toast.error(errorMessage(e))
  } finally {
    paying.value = false
  }
}

async function sync() {
  paying.value = true
  if (await syncPayment(props.name)) await load()
  paying.value = false
}

function startReturn() {
  dialog.confirm({
    title: 'Request a return?',
    message: 'A return booking will be created that sends this parcel back to the sender.',
    confirmLabel: 'Request return',
    onConfirm: async () => {
      let ret: string
      try {
        ret = await call('courier.api.raise_return', { name: props.name })
      } catch (e) {
        toast.error(errorMessage(e))
        throw e
      }
      toast.success(`Return ${ret} created`)
      router.push(`/track/${ret}`)
    },
  })
}
</script>

<template>
  <PageHeader>
    <Breadcrumbs
      :items="[
        { label: 'Dashboard', route: '/' },
        { label: name, route: `/track/${name}` },
      ]"
    />
    <div class="flex items-center gap-2">
      <Button
        v-if="status === 'Delivered'"
        variant="subtle"
        icon-left="lucide-undo-2"
        @click="startReturn"
      >Request return</Button>
      <Button
        v-if="info && status !== 'Unpaid'"
        variant="solid"
        icon-left="lucide-printer"
        :route="`/label/${name}`"
      >Shipping label</Button>
    </div>
  </PageHeader>

  <div class="mx-auto w-full max-w-6xl space-y-5 p-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-semibold text-ink-gray-9">{{ name }}</h1>
        <p class="mt-1 text-p-base text-ink-gray-6">Follow your parcel from pickup to delivery.</p>
      </div>
      <StatusBadge v-if="info" :status="status" size="lg" />
    </div>

    <ErrorMessage v-if="error" :message="error" />

    <Alert
      v-if="status === 'Unpaid'"
      theme="amber"
      title="Waiting for payment"
      description="Shipment processing starts once your payment is confirmed."
    >
      <template #footer>
        <div class="mt-3 flex gap-2">
          <Button variant="solid" :loading="paying" @click="payNow">Pay now</Button>
          <Button :loading="paying" icon-left="lucide-refresh-cw" @click="sync">Sync payment</Button>
        </div>
      </template>
    </Alert>

    <div v-if="info" class="grid grid-cols-1 items-start gap-5 lg:grid-cols-3">
      <SectionCard
        class="lg:col-span-2"
        title="Shipment journey"
        description="Updates are recorded from scan events."
      >
        <template #actions>
          <span class="flex items-center gap-1.5 text-p-sm text-ink-gray-5">
            <span class="size-2 rounded-full bg-surface-green-3" /> Live
          </span>
        </template>

        <ol>
          <li v-for="(s, i) in steps" :key="s.title + i" class="relative flex gap-3 pb-6 last:pb-0">
            <span
              v-if="i < steps.length - 1"
              class="absolute start-[9px] top-5 h-full w-px"
              :class="s.state === 'done' ? 'bg-surface-green-3' : 'bg-outline-gray-2'"
            />
            <span
              class="relative z-10 mt-0.5 flex size-5 shrink-0 items-center justify-center rounded-full"
              :class="s.state === 'done'
                ? 'bg-surface-green-3 text-ink-white'
                : 'border border-outline-gray-3 bg-surface-elevation-1'"
            >
              <span v-if="s.state === 'done'" class="lucide-check size-3" />
            </span>
            <div class="min-w-0">
              <p
                class="text-base"
                :class="s.state === 'done' ? 'font-medium text-ink-gray-9' : 'text-ink-gray-5'"
              >{{ s.title }}</p>
              <p v-if="s.hub" class="text-p-sm text-ink-gray-6">{{ s.hub }}</p>
              <p v-if="s.when" class="text-p-sm text-ink-gray-5">{{ formatDateTime(s.when) }}</p>
            </div>
          </li>
        </ol>
      </SectionCard>

      <SectionCard title="Delivery progress">
        <Progress :value="progress" size="md" />
        <p class="mt-2 text-p-sm text-ink-gray-5">{{ progress }}% complete</p>
        <p class="mt-4 text-p-sm text-ink-gray-5">
          This page refreshes automatically while your parcel is on the move.
        </p>
      </SectionCard>
    </div>

    <div v-else-if="!error" class="py-16 text-center text-p-base text-ink-gray-5">Loading shipment…</div>
  </div>
</template>
