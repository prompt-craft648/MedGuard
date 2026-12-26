<template>
  <span :class="badgeClass" v-bind="restAttrs">
    <span v-if="dot" :class="dotClass" aria-hidden="true" />
    <slot />
  </span>
</template>

<script setup>
import { computed, useAttrs } from 'vue'
import { cva } from 'class-variance-authority'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  variant: {
    type: String,
    default: 'neutral',
    validator: (v) => ['neutral', 'safe', 'warning', 'danger', 'outline'].includes(v),
  },
  dot: {
    type: Boolean,
    default: false,
  },
  size: {
    type: String,
    default: 'md',
    validator: (v) => ['sm', 'md'].includes(v),
  },
})

const attrs = useAttrs()

const badgeVariants = cva(
  'inline-flex items-center gap-1.5 rounded-md border font-medium leading-none whitespace-nowrap',
  {
    variants: {
      variant: {
        neutral:
          'border-transparent bg-zinc-100 text-zinc-700 dark:bg-zinc-800/90 dark:text-zinc-300',
        safe:
          'border-emerald-200/80 bg-emerald-50 text-emerald-700 dark:border-emerald-800/60 dark:bg-emerald-950/50 dark:text-emerald-300',
        warning:
          'border-amber-200/80 bg-amber-50 text-amber-700 dark:border-amber-800/60 dark:bg-amber-950/50 dark:text-amber-300',
        danger:
          'border-rose-200/80 bg-rose-50 text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300',
        outline:
          'border-zinc-200 bg-transparent text-zinc-600 dark:border-zinc-700 dark:text-zinc-300',
      },
      size: {
        sm: 'px-1.5 py-0.5 text-[11px]',
        md: 'px-2 py-1 text-xs',
      },
    },
    defaultVariants: {
      variant: 'neutral',
      size: 'md',
    },
  },
)

const DOT_COLOR_MAP = {
  neutral: 'bg-zinc-500 dark:bg-zinc-400',
  safe: 'bg-emerald-600 dark:bg-emerald-400',
  warning: 'bg-amber-600 dark:bg-amber-400',
  danger: 'bg-rose-600 dark:bg-rose-400',
  outline: 'bg-zinc-400 dark:bg-zinc-500',
}

const badgeClass = computed(() =>
  cn(badgeVariants({ variant: props.variant, size: props.size }), attrs.class),
)

const dotClass = computed(() =>
  cn('h-1.5 w-1.5 shrink-0 rounded-full', DOT_COLOR_MAP[props.variant]),
)

const restAttrs = computed(() => {
  const { class: _cls, ...rest } = attrs
  return rest
})
</script>
