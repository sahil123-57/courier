<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from 'vue'
import { Alert, Breadcrumbs, Button, call, FormControl, PageHeader, TabButtons, toast } from 'frappe-ui'
import { Html5Qrcode } from 'html5-qrcode'
import SectionCard from '../components/SectionCard.vue'
import SignaturePad from '../components/SignaturePad.vue'
import StatusBadge from '../components/StatusBadge.vue'
import { account } from '../lib/account'
import { uploadFile } from '../lib/upload'
import { errorMessage } from '../lib/utils'

const scanTypes = [
  { label: 'Pickup', value: 'pickup' },
  { label: 'Hub in', value: 'hub_in' },
  { label: 'Hub out', value: 'hub_out' },
  { label: 'Delivered', value: 'deliver' },
]
const scanType = ref('pickup')
const token = ref('')
const proof = ref<File | null>(null)
const pad = ref<InstanceType<typeof SignaturePad>>()
const running = ref(false)
const cameraError = ref('')
const history = ref<{ booking: string; status: string; ok: boolean; note: string; at: string }[]>([])
let reader: Html5Qrcode | null = null
let busy = false

const allowed = computed(() => account.isAgent || account.isManager)

async function uploadProof(): Promise<string | null> {
  return proof.value ? uploadFile(proof.value, proof.value.name) : null
}

async function uploadSignature(): Promise<string | null> {
  const blob = await pad.value?.toBlob()
  return blob ? uploadFile(blob, 'signature.png') : null
}

async function handle(text: string) {
  const value = (text || '').trim()
  if (!value || busy) return
  busy = true
  const at = new Date().toLocaleTimeString('en-IN', { hour: 'numeric', minute: '2-digit', second: '2-digit' })
  try {
    const deliver = scanType.value === 'deliver'
    const proofUrl = deliver ? await uploadProof() : null
    const signatureUrl = deliver ? await uploadSignature() : null
    const r: any = await call('courier.api.scan_booking', {
      token: value,
      scan_type: scanType.value,
      proof: proofUrl,
      signature: signatureUrl,
    })
    history.value.unshift({ booking: r.booking, status: r.status, ok: true, at, note: r.duplicate ? 'Already scanned' : 'Scan accepted' })
    r.duplicate ? toast.info(`${r.booking} was already scanned`) : toast.success(`${r.booking}: ${r.status}`)
    if (deliver) {
      proof.value = null
      pad.value?.clear()
    }
    token.value = ''
  } catch (e) {
    const note = errorMessage(e)
    history.value.unshift({ booking: 'Rejected', status: '', ok: false, at, note })
    toast.error(note)
  } finally {
    history.value = history.value.slice(0, 8)
    setTimeout(() => (busy = false), 1800)
  }
}

async function start() {
  cameraError.value = ''
  try {
    reader = new Html5Qrcode('qr-reader')
    await reader.start({ facingMode: 'environment' }, { fps: 10, qrbox: { width: 240, height: 240 } }, handle, () => {})
    running.value = true
  } catch (e: any) {
    reader = null
    cameraError.value = 'The camera could not start. Allow camera access in your browser, or paste the token below.'
  }
}

async function stop() {
  try {
    await reader?.stop()
    reader?.clear()
  } catch {}
  reader = null
  running.value = false
}

onBeforeUnmount(stop)
</script>

<template>
  <PageHeader>
    <Breadcrumbs :items="[{ label: 'Scanner', route: '/scan' }]" />
  </PageHeader>

  <div class="mx-auto w-full max-w-xl space-y-5 p-5">
    <div>
      <h1 class="text-2xl font-semibold text-ink-gray-9">Parcel scanner</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Choose the scan type, then point the camera at the label.</p>
    </div>

    <Alert v-if="account.loaded && !allowed" theme="red" title="Agents only" description="Your account is not set up as a delivery agent." />

    <template v-else>
      <SectionCard title="Scan type">
        <TabButtons v-model="scanType" :options="scanTypes" />
        <div v-if="scanType === 'deliver'" class="mt-4">
          <label class="mb-1 block text-p-sm text-ink-gray-6">Proof of delivery (photo, optional)</label>
          <input
            type="file"
            accept="image/*"
            capture="environment"
            class="block w-full text-p-base text-ink-gray-7 file:me-3 file:rounded-3 file:border-0 file:bg-surface-gray-3 file:px-3 file:py-1.5 file:text-p-sm file:text-ink-gray-8"
            @change="proof = ($event.target as HTMLInputElement).files?.[0] || null"
          />
          <label class="mb-1 mt-4 block text-p-sm text-ink-gray-6">Recipient signature (optional)</label>
          <SignaturePad ref="pad" />
        </div>
      </SectionCard>

      <SectionCard title="Camera">
        <div id="qr-reader" class="overflow-hidden rounded-5 bg-surface-gray-2" :class="{ 'min-h-[260px]': running }" />
        <div v-if="!running" class="flex flex-col items-center gap-3 py-8 text-center">
          <div class="rounded-full bg-surface-gray-2 p-3 text-ink-gray-5"><span class="lucide-scan-line size-6" /></div>
          <p class="text-p-base text-ink-gray-6">The camera starts when you tap the button.</p>
        </div>
        <p v-if="cameraError" class="mt-3 text-p-sm text-ink-red-4">{{ cameraError }}</p>
        <Button class="mt-3 w-full" size="md" :variant="running ? 'subtle' : 'solid'" :icon-left="running ? 'lucide-video-off' : 'lucide-camera'" @click="running ? stop() : start()">
          {{ running ? 'Stop camera' : 'Start camera' }}
        </Button>
      </SectionCard>

      <SectionCard title="Or paste a token">
        <div class="flex gap-2">
          <div class="flex-1"><FormControl v-model="token" type="text" placeholder="BKG-00001.abcdef…" /></div>
          <Button variant="solid" :disabled="!token" @click="handle(token)">Scan</Button>
        </div>
      </SectionCard>

      <SectionCard v-if="history.length" title="Recent scans">
        <ul class="divide-y divide-outline-gray-1">
          <li v-for="(h, i) in history" :key="i" class="flex items-center justify-between gap-3 py-2.5">
            <div class="min-w-0">
              <p class="text-base font-medium" :class="h.ok ? 'text-ink-gray-9' : 'text-ink-red-4'">{{ h.booking }}</p>
              <p class="truncate text-p-sm text-ink-gray-5">{{ h.note }} · {{ h.at }}</p>
            </div>
            <StatusBadge v-if="h.status" :status="h.status" />
          </li>
        </ul>
      </SectionCard>
    </template>
  </div>
</template>
