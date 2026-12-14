<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { FormControl } from 'frappe-ui'
import { CityOption, loadCities, loadCountries, loadStates, Option } from '../lib/locations'

const country = defineModel<string>('country', { default: '' })
const state = defineModel<string>('state', { default: '' })
const city = defineModel<string>('city', { default: '' })
const emit = defineEmits<{ coords: [point: [number, number] | null] }>()

const countries = ref<Option[]>([])
const states = ref<Option[]>([])
const cities = ref<CityOption[]>([])

onMounted(async () => {
  countries.value = await loadCountries().catch(() => [])
})

watch(
  country,
  async c => {
    states.value = c ? await loadStates(c).catch(() => []) : []
    if (!states.value.length) cities.value = c ? await loadCities(c, '').catch(() => []) : []
  },
  { immediate: true },
)
watch(
  state,
  async s => {
    cities.value = country.value && s ? await loadCities(country.value, s).catch(() => []) : cities.value
  },
  { immediate: true },
)

const point = computed<[number, number] | null>(() => {
  const c = cities.value.find(x => x.value === city.value)
  return c?.lat && c?.lng ? [Number(c.lat), Number(c.lng)] : null
})
watch(point, p => emit('coords', p), { immediate: true })

const needState = computed(() => states.value.length > 0)
const manualCity = computed(() => !!country.value && (!needState.value || !!state.value) && !cities.value.length)

function onCountry(v: string) {
  country.value = v
  state.value = ''
  city.value = ''
}
function onState(v: string) {
  state.value = v
  city.value = ''
}
</script>

<template>
  <div class="grid grid-cols-1 gap-4 sm:grid-cols-3">
    <FormControl
      type="combobox"
      label="Country"
      required
      :options="countries"
      :model-value="country"
      placeholder="Search country"
      @update:model-value="onCountry"
    />
    <FormControl
      type="combobox"
      label="State / province"
      :options="states"
      :model-value="state"
      :disabled="!country || !needState"
      :placeholder="country && !needState ? 'Not applicable' : 'Search state'"
      @update:model-value="onState"
    />
    <FormControl
      v-if="manualCity"
      v-model="city"
      type="text"
      label="City"
      required
      placeholder="Type the city name"
    />
    <FormControl
      v-else
      type="combobox"
      label="City"
      required
      :options="cities"
      :model-value="city"
      :disabled="!country || (needState && !state)"
      placeholder="Search city"
      @update:model-value="city = $event"
    />
  </div>
</template>
