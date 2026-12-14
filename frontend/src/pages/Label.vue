<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { Breadcrumbs, Button, call, ErrorMessage, PageHeader, useColorScheme } from 'frappe-ui'
import QRCode from 'qrcode'
import { errorMessage } from '../lib/utils'

const props = defineProps<{ name: string }>()

type LabelData = {
  booking: string
  token: string
  sender: string[]
  recipient: string[]
  weight_kg: number
  service_level: string
}
const label = ref<LabelData | null>(null)
const error = ref('')
const qr = ref<HTMLCanvasElement>()

// A label is always printed in light colors, whatever theme the page uses
const { colorScheme, setColorScheme } = useColorScheme()
let before: string | null = null
const toLight = () => { before = colorScheme.value; setColorScheme('light') }
const restore = () => { if (before) setColorScheme(before as any); before = null }
window.addEventListener('beforeprint', toLight)
window.addEventListener('afterprint', restore)
onBeforeUnmount(() => {
  window.removeEventListener('beforeprint', toLight)
  window.removeEventListener('afterprint', restore)
})

onMounted(async () => {
  try {
    label.value = await call('courier.api.get_label', { name: props.name })
    await nextTick()
    if (qr.value && label.value?.token) {
      await QRCode.toCanvas(qr.value, label.value.token, { width: 180, margin: 1 })
    }
  } catch (e) {
    error.value = errorMessage(e)
  }
})

function print() { window.print() }
const lines = (a: string[]) => a.slice(1).filter(Boolean).join(', ')
</script>

<template>
  <PageHeader class="print-hidden">
    <Breadcrumbs
      :items="[
        { label: 'Dashboard', route: '/' },
        { label: name, route: `/track/${name}` },
        { label: 'Shipping label', route: `/label/${name}` },
      ]"
    />
    <Button variant="solid" icon-left="lucide-printer" :disabled="!label" @click="print">
      Print label
    </Button>
  </PageHeader>

  <div class="mx-auto w-full max-w-2xl space-y-4 p-5">
    <div class="print-hidden">
      <h1 class="text-2xl font-semibold text-ink-gray-9">Shipping label</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Print this label and attach it to your parcel.</p>
    </div>

    <ErrorMessage v-if="error" :message="error" />

    <div v-if="label" class="rounded-lg border border-outline-gray-3 bg-surface-elevation-1 p-6 text-ink-gray-9">
      <div class="flex items-center gap-3 border-b border-dashed border-outline-gray-3 pb-4">
        <div class="flex size-8 items-center justify-center rounded-md bg-[#171717] text-white">
          <span class="lucide-package size-4" />
        </div>
        <span class="text-lg font-semibold">CourierFlow</span>
        <span class="ms-auto text-p-sm font-medium text-ink-gray-5">Shipping label</span>
      </div>

      <div class="border-b border-dashed border-outline-gray-3 py-4">
        <p class="text-p-sm text-ink-gray-5">Booking reference</p>
        <p class="text-2xl font-semibold">{{ label.booking }}</p>
      </div>

      <div class="grid grid-cols-1 gap-5 border-b border-dashed border-outline-gray-3 py-4 sm:grid-cols-2">
        <div>
          <p class="text-p-sm text-ink-gray-5">From</p>
          <p class="text-base font-semibold">{{ label.sender[0] }}</p>
          <p class="mt-1 text-p-base text-ink-gray-7">{{ lines(label.sender) }}</p>
        </div>
        <div>
          <p class="text-p-sm text-ink-gray-5">To</p>
          <p class="text-base font-semibold">{{ label.recipient[0] }}</p>
          <p class="mt-1 text-p-base text-ink-gray-7">{{ lines(label.recipient) }}</p>
        </div>
      </div>

      <div class="flex items-end justify-between gap-4 pt-4">
        <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-base">
          <dt class="text-ink-gray-5">Weight</dt>
          <dd class="font-semibold">{{ label.weight_kg }} kg</dd>
          <dt class="text-ink-gray-5">Service</dt>
          <dd class="font-semibold">{{ label.service_level }}</dd>
        </dl>
        <div class="flex flex-col items-center">
          <canvas ref="qr" />
          <p class="mt-1 text-p-sm text-ink-gray-5">Scan to process shipment</p>
        </div>
      </div>

      <p class="mt-5 border-t border-dashed border-outline-gray-3 pt-3 text-center text-p-sm text-ink-gray-5">
        Handle with care · CourierFlow Logistics
      </p>
    </div>
  </div>
</template>
