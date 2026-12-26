<template>
  <component :is="as" :class="rootClass" v-bind="restAttrs">
    <template v-if="hasChromeSlots">
      <div
        v-if="$slots.header"
        class="border-b border-zinc-200/70 px-5 py-3.5 dark:border-zinc-800/80"
      >
        <slot name="header" />
      </div>
      <div :class="paddingClass">
        <slot />
      </div>
      <div
        v-if="$slots.footer"
        class="border-t border-zinc-200/70 px-5 py-3.5 dark:border-zinc-800/80"
      >
        <slot name="footer" />
      </div>
    </template>
    <slot v-else />
  </component>
</template>

<script setup>
import { computed, useAttrs, useSlots } from 'vue'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  as: {
    type: String,
    default: 'div',
  },
  padding: {
    type: String,
    default: 'md',
    validator: (v) => ['none', 'sm', 'md', 'lg'].includes(v),
  },
  interactive: {
    type: Boolean,
    default: false,
  },
})

const attrs = useAttrs()
const slots = useSlots()

const PADDING_MAP = {
  none: '',
  sm: 'p-4',
  md: 'p-5',
  lg: 'p-6',
}

const hasChromeSlots = computed(() => Boolean(slots.header || slots.footer))
const paddingClass = computed(() => PADDING_MAP[props.padding] || '')

const rootClass = computed(() =>
  cn(
    'rounded-xl border border-zinc-200/80 bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.03)] dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:shadow-[0_1px_2px_rgba(0,0,0,0.25)]',
    !hasChromeSlots.value && paddingClass.value,
    props.interactive &&
      'cursor-pointer transition-colors duration-150 hover:border-zinc-300 dark:hover:border-zinc-700',
    attrs.class,
  ),
)

const restAttrs = computed(() => {
  const { class: _cls, ...rest } = attrs
  return rest
})
</script>
