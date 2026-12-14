<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { Alert, Breadcrumbs, Button, call, ErrorMessage, FormControl, PageHeader, toast } from 'frappe-ui'
import LocationFields from '../components/LocationFields.vue'
import RouteMap from '../components/RouteMap.vue'
import SectionCard from '../components/SectionCard.vue'
import { Checkout, openCheckout, syncPayment } from '../lib/pay'
import { errorMessage, inr } from '../lib/utils'

const router = useRouter()

const form = reactive({
  sender_name: '',
  sender_phone: '',
  sender_email: '',
  sender_address: '',
  origin_country: 'IN',
  origin_state: 'DL',
  origin_city: 'Delhi',
  recipient_name: '',
  recipient_phone: '',
  recipient_email: '',
  recipient_address: '',
  destination_country: 'IN',
  destination_state: 'MH',
  destination_city: 'Pune',
  weight_kg: '' as string | number,
  service_level: 'Standard',
})

const serviceOptions = [
  { label: 'Standard (3 to 5 days)', value: 'Standard' },
  { label: 'Express (1 to 2 days)', value: 'Express' },
]

const error = ref('')
const origin = ref<[number, number] | null>(null)
const destination = ref<[number, number] | null>(null)
const quote = ref<{ amount: number; lane: string; distance_km: number } | null>(null)
const quoteError = ref('')
const quoting = ref(false)
const busy = ref(false)
const pay = ref<Checkout | null>(null)
const awaitingPayment = ref(false)

const newKey = () => (crypto?.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random()}`)
const bookingKey = ref(newKey())

// Price the shipment whenever a pricing input changes
let timer: ReturnType<typeof setTimeout> | undefined
async function refreshQuote() {
  quote.value = null
  quoteError.value = ''
  const w = Number(form.weight_kg)
  if (!form.origin_city || !form.destination_city || !(w > 0)) return
  quoting.value = true
  try {
    quote.value = await call('courier.api.get_quote', {
      origin_city: form.origin_city,
      destination_city: form.destination_city,
      service_level: form.service_level,
      weight_kg: w,
      origin_country: form.origin_country,
      origin_state: form.origin_state,
      destination_country: form.destination_country,
      destination_state: form.destination_state,
    })
  } catch (e) {
    quoteError.value = errorMessage(e)
  } finally {
    quoting.value = false
  }
}
watch(
  () => [
    form.origin_country, form.origin_state, form.origin_city,
    form.destination_country, form.destination_state, form.destination_city,
    form.weight_kg, form.service_level,
  ],
  () => {
    clearTimeout(timer)
    timer = setTimeout(refreshQuote, 500)
  },
)

const required: [keyof typeof form, string][] = [
  ['sender_name', 'Sender name'],
  ['sender_phone', 'Sender phone'],
  ['sender_address', 'Sender address'],
  ['origin_city', 'Pickup city'],
  ['recipient_name', 'Recipient name'],
  ['recipient_phone', 'Recipient phone'],
  ['recipient_address', 'Recipient address'],
  ['destination_city', 'Destination city'],
]

function validate() {
  error.value = ''
  for (const [key, title] of required) {
    if (!String(form[key] || '').trim()) {
      error.value = `${title} is required.`
      toast.error(error.value)
      return false
    }
  }
  for (const key of ['sender_email', 'recipient_email'] as const) {
    if (form[key] && !/^\S+@\S+\.\S+$/.test(form[key])) {
      error.value = 'Enter a valid email address or leave it empty.'
      toast.error(error.value)
      return false
    }
  }
  if (!(Number(form.weight_kg) > 0)) {
    error.value = 'Enter a parcel weight greater than 0 kg.'
    toast.error(error.value)
    return false
  }
  return true
}

function paid(booking: string) {
  bookingKey.value = newKey()
  toast.success(`Payment received for ${booking}`)
  router.push(`/track/${booking}`)
}

async function startCheckout() {
  if (!pay.value) return
  try {
    const opened = await openCheckout(pay.value, () => paid(pay.value!.booking), () => (awaitingPayment.value = true))
    if (!opened) awaitingPayment.value = false
  } catch (e) {
    toast.error(errorMessage(e))
    awaitingPayment.value = true
  }
}

async function book() {
  if (!validate()) return
  busy.value = true
  try {
    pay.value = await call('courier.api.create_booking', { data: { ...form, booking_key: bookingKey.value } })
    toast.success(`Booking ${pay.value!.booking} created`)
    await startCheckout()
  } catch (e) {
    error.value = errorMessage(e)
    toast.error(error.value)
  } finally {
    busy.value = false
  }
}

async function sync() {
  if (pay.value && (await syncPayment(pay.value.booking))) paid(pay.value.booking)
}

async function simulate() {
  if (!pay.value) return
  try {
    await call('courier.api.dev_simulate_payment', { name: pay.value.booking })
    paid(pay.value.booking)
  } catch (e) {
    toast.error(errorMessage(e))
  }
}

onMounted(() => window.scrollTo(0, 0))
</script>

<template>
  <PageHeader>
    <Breadcrumbs
      :items="[
        { label: 'Dashboard', route: '/' },
        { label: 'New booking', route: '/book' },
      ]"
    />
  </PageHeader>

  <div class="mx-auto w-full max-w-6xl p-5">
    <div class="mb-5">
      <h1 class="text-2xl font-semibold text-ink-gray-9">Book a shipment</h1>
      <p class="mt-1 text-p-base text-ink-gray-6">Enter the pickup and delivery details, then pay to confirm.</p>
    </div>

    <ErrorMessage v-if="error" class="mb-4" :message="error" />

    <div class="grid grid-cols-1 items-start gap-5 lg:grid-cols-3">
      <div class="space-y-5 lg:col-span-2">
        <SectionCard title="Sender" description="Where should we pick up the parcel?">
          <div class="space-y-4">
            <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <FormControl v-model="form.sender_name" label="Name" required placeholder="Full name" />
              <FormControl v-model="form.sender_phone" label="Phone" required type="tel" placeholder="+91 98765 43210" />
              <FormControl v-model="form.sender_email" label="Email (optional)" type="email" placeholder="name@example.com" />
            </div>
            <FormControl v-model="form.sender_address" label="Address" required type="textarea" :rows="2" placeholder="Street, area, landmark" />
            <LocationFields
              v-model:country="form.origin_country"
              v-model:state="form.origin_state"
              v-model:city="form.origin_city"
              @coords="origin = $event"
            />
          </div>
        </SectionCard>

        <SectionCard title="Recipient" description="Who will receive this shipment?">
          <div class="space-y-4">
            <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <FormControl v-model="form.recipient_name" label="Name" required placeholder="Full name" />
              <FormControl v-model="form.recipient_phone" label="Phone" required type="tel" placeholder="+91 98765 43210" />
              <FormControl v-model="form.recipient_email" label="Email (optional)" type="email" placeholder="name@example.com" />
            </div>
            <FormControl v-model="form.recipient_address" label="Address" required type="textarea" :rows="2" placeholder="Street, area, landmark" />
            <LocationFields
              v-model:country="form.destination_country"
              v-model:state="form.destination_state"
              v-model:city="form.destination_city"
              @coords="destination = $event"
            />
          </div>
        </SectionCard>

        <SectionCard title="Route" description="Blue marks the pickup, green marks the destination.">
          <RouteMap :origin="origin" :destination="destination" />
        </SectionCard>

        <SectionCard title="Parcel" description="Weight and delivery speed.">
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <FormControl v-model="form.weight_kg" label="Weight (kg)" required type="number" placeholder="e.g. 2.5" />
            <FormControl v-model="form.service_level" label="Service level" type="select" :options="serviceOptions" />
          </div>
        </SectionCard>
      </div>

      <aside class="space-y-4 lg:sticky lg:top-5">
        <SectionCard title="Booking summary">
          <dl class="space-y-3 text-base">
            <div class="flex items-start justify-between gap-3">
              <dt class="text-ink-gray-5">From</dt>
              <dd class="text-end text-ink-gray-8">{{ form.origin_city || '—' }}</dd>
            </div>
            <div class="flex items-start justify-between gap-3">
              <dt class="text-ink-gray-5">To</dt>
              <dd class="text-end text-ink-gray-8">{{ form.destination_city || '—' }}</dd>
            </div>
            <div class="flex items-start justify-between gap-3">
              <dt class="text-ink-gray-5">Service</dt>
              <dd class="text-end text-ink-gray-8">{{ form.service_level }}</dd>
            </div>
            <div class="flex items-start justify-between gap-3">
              <dt class="text-ink-gray-5">Weight</dt>
              <dd class="text-end text-ink-gray-8">{{ form.weight_kg ? `${form.weight_kg} kg` : '—' }}</dd>
            </div>
            <div v-if="quote" class="flex items-start justify-between gap-3">
              <dt class="text-ink-gray-5">Shipment type</dt>
              <dd class="text-end text-ink-gray-8">
                {{ quote.lane }}<span v-if="quote.distance_km"> · {{ Math.round(quote.distance_km) }} km</span>
              </dd>
            </div>
            <div class="flex items-center justify-between gap-3 border-t border-outline-gray-1 pt-3">
              <dt class="font-medium text-ink-gray-7">Price</dt>
              <dd class="text-xl font-semibold text-ink-gray-9">
                <span v-if="quoting" class="text-p-base font-normal text-ink-gray-5">Calculating…</span>
                <span v-else>{{ quote ? inr(quote.amount) : '—' }}</span>
              </dd>
            </div>
          </dl>
          <p v-if="quoteError" class="mt-2 text-p-sm text-ink-red-4">{{ quoteError }}</p>
          <p v-else-if="!quote && !quoting" class="mt-2 text-p-sm text-ink-gray-5">
            Add the parcel weight to see the price.
          </p>

          <Button class="mt-4 w-full" variant="solid" size="md" icon-left="lucide-credit-card" :loading="busy" @click="book">
            Continue to payment
          </Button>
        </SectionCard>

        <SectionCard v-if="awaitingPayment && pay" title="Payment not finished">
          <p class="text-p-base text-ink-gray-7">
            Booking {{ pay.booking }} is saved. Pay now, or sync if you already paid.
          </p>
          <div class="mt-3 flex gap-2">
            <Button variant="solid" class="flex-1" @click="startCheckout">Pay now</Button>
            <Button class="flex-1" icon-left="lucide-refresh-cw" @click="sync">Sync payment</Button>
          </div>
        </SectionCard>

        <Alert
          v-if="pay && !pay.key_id"
          theme="amber"
          title="Development payment mode"
          :description="`Booking ${pay.booking} was created. Razorpay keys are not configured on this site.`"
          :primary-action="{ label: 'Simulate payment', onClick: simulate }"
        />
      </aside>
    </div>
  </div>
</template>
