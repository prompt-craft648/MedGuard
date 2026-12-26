<template>
  <div
    class="relative inline-flex shrink-0 items-center justify-center"
    :style="{ width: `${size}px`, height: `${size}px` }"
    role="progressbar"
    :aria-valuenow="Math.round(clampedValue)"
    aria-valuemin="0"
    aria-valuemax="100"
  >
    <svg
      :width="size"
      :height="size"
      :viewBox="`0 0 ${size} ${size}`"
      class="-rotate-90"
      aria-hidden="true"
    >
      <circle
        :cx="center"
        :cy="center"
        :r="radius"
        fill="none"
        :stroke-width="strokeWidth"
        class="stroke-zinc-100 dark:stroke-zinc-800/90"
      />
      <circle
        :cx="center"
        :cy="center"
        :r="radius"
        fill="none"
        :stroke-width="strokeWidth"
        stroke-linecap="round"
        :stroke-dasharray="circumference"
        :stroke-dashoffset="dashOffset"
        :class="['transition-[stroke-dashoffset] duration-500 ease-out', toneStrokeClass]"
      />
    </svg>

    <div
      class="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center tabular-nums"
    >
      <slot>
        <span
          v-if="showValue"
          class="text-lg font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
        >
          {{ Math.round(clampedValue) }}%
        </span>
      </slot>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  value: {
    type: Number,
    default: 0,
  },
  size: {
    type: Number,
    default: 96,
  },
  strokeWidth: {
    type: Number,
    default: 8,
  },
  tone: {
    type: String,
    default: 'emerald',
    validator: (v) => ['emerald', 'amber', 'rose', 'zinc'].includes(v),
  },
  showValue: {
    type: Boolean,
    default: false,
  },
})

const TONE_STROKE_MAP = {
  emerald: 'stroke-emerald-600 dark:stroke-emerald-500',
  amber: 'stroke-amber-500 dark:stroke-amber-400',
  rose: 'stroke-rose-600 dark:stroke-rose-500',
  zinc: 'stroke-zinc-900 dark:stroke-zinc-100',
}

const clampedValue = computed(() => {
  const num = Number(props.value)
  if (!Number.isFinite(num)) return 0
  return Math.min(100, Math.max(0, num))
})

const center = computed(() => props.size / 2)
const radius = computed(() => Math.max(4, (props.size - props.strokeWidth) / 2))
const circumference = computed(() => 2 * Math.PI * radius.value)
const dashOffset = computed(
  () => circumference.value * (1 - clampedValue.value / 100),
)
const toneStrokeClass = computed(
  () => TONE_STROKE_MAP[props.tone] || TONE_STROKE_MAP.emerald,
)
</script>
