<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import L from 'leaflet'

type Point = [number, number] | null
const props = defineProps<{ origin: Point; destination: Point }>()

const el = ref<HTMLDivElement>()
let map: L.Map | null = null
let layer: L.LayerGroup | null = null

function draw() {
  if (!map || !layer) return
  layer.clearLayers()
  const pts: [number, number][] = []
  const marker = (p: [number, number], color: string, label: string) =>
    L.circleMarker(p, { radius: 8, color, fillColor: color, fillOpacity: 1, weight: 2 })
      .bindPopup(label)
      .addTo(layer!)

  if (props.origin) { marker(props.origin, '#2563eb', 'Pickup'); pts.push(props.origin) }
  if (props.destination) { marker(props.destination, '#16a34a', 'Destination'); pts.push(props.destination) }
  if (pts.length === 2) {
    L.polyline(pts, { color: '#64748b', weight: 2, dashArray: '6 6' }).addTo(layer)
    map.fitBounds(L.latLngBounds(pts), { padding: [40, 40] })
  } else if (pts.length === 1) {
    map.setView(pts[0], 7)
  }
}

onMounted(async () => {
  await nextTick()
  if (!el.value) return
  map = L.map(el.value, { scrollWheelZoom: false }).setView([22.59, 78.96], 4)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(map)
  layer = L.layerGroup().addTo(map)
  draw()
  setTimeout(() => map?.invalidateSize(), 150)
})

watch(() => [props.origin, props.destination], draw)
onBeforeUnmount(() => map?.remove())
</script>

<template>
  <div ref="el" class="z-0 h-72 w-full overflow-hidden rounded-lg border border-outline-gray-1" />
</template>
