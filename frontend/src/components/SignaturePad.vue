<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { Button } from 'frappe-ui'

const canvas = ref<HTMLCanvasElement>()
const drawn = ref(false)
let drawing = false

function point(e: PointerEvent) {
  const rect = canvas.value!.getBoundingClientRect()
  return { x: ((e.clientX - rect.left) / rect.width) * canvas.value!.width, y: ((e.clientY - rect.top) / rect.height) * canvas.value!.height }
}

function start(e: PointerEvent) {
  drawing = true
  const ctx = canvas.value!.getContext('2d')!
  const p = point(e)
  ctx.beginPath()
  ctx.moveTo(p.x, p.y)
  canvas.value!.setPointerCapture(e.pointerId)
}
function move(e: PointerEvent) {
  if (!drawing) return
  const ctx = canvas.value!.getContext('2d')!
  const p = point(e)
  ctx.lineTo(p.x, p.y)
  ctx.stroke()
  drawn.value = true
}
function end() {
  drawing = false
}

function prepare() {
  const ctx = canvas.value!.getContext('2d')!
  ctx.fillStyle = '#ffffff'
  ctx.fillRect(0, 0, canvas.value!.width, canvas.value!.height)
  ctx.strokeStyle = '#111111'
  ctx.lineWidth = 3
  ctx.lineCap = 'round'
  ctx.lineJoin = 'round'
}

function clear() {
  prepare()
  drawn.value = false
}

/** The signature as a PNG, or null when nothing has been drawn. */
function toBlob(): Promise<Blob | null> {
  if (!drawn.value) return Promise.resolve(null)
  return new Promise(resolve => canvas.value!.toBlob(b => resolve(b), 'image/png'))
}

onMounted(prepare)
defineExpose({ toBlob, clear, drawn })
</script>

<template>
  <div>
    <canvas
      ref="canvas"
      width="600"
      height="220"
      class="w-full touch-none rounded-5 border border-outline-gray-2 bg-white"
      @pointerdown="start"
      @pointermove="move"
      @pointerup="end"
      @pointerleave="end"
    />
    <div class="mt-2 flex items-center justify-between">
      <p class="text-p-sm text-ink-gray-5">Ask the recipient to sign above (optional).</p>
      <Button size="sm" variant="ghost" icon-left="lucide-eraser" @click="clear">Clear</Button>
    </div>
  </div>
</template>
