import { call } from 'frappe-ui'

export type Option = { label: string; value: string }
export type CityOption = Option & { lat?: number; lng?: number }

const cache = new Map<string, Promise<any>>()

function cached<T>(key: string, load: () => Promise<T>): Promise<T> {
  if (!cache.has(key)) {
    cache.set(
      key,
      load().catch(e => {
        cache.delete(key)
        throw e
      }),
    )
  }
  return cache.get(key) as Promise<T>
}

export const loadCountries = () =>
  cached<Option[]>('countries', async () =>
    ((await call('courier.api.get_countries') as any[])).map((c: any) => ({ label: c.name, value: c.code })),
  )

export const loadStates = (country: string) =>
  cached<Option[]>(`states:${country}`, async () =>
    ((await call('courier.api.get_states', { country })) as any[]).map((s: any) => ({ label: s.name, value: s.code })),
  )

export const loadCities = (country: string, state: string) =>
  cached<CityOption[]>(`cities:${country}:${state}`, async () =>
    ((await call('courier.api.get_cities', { country, state: state || null })) as any[]).map((c: any) => ({
      label: c.name,
      value: c.name,
      lat: c.lat,
      lng: c.lng,
    })),
  )
