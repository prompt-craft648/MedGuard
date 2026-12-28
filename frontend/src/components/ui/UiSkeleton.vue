<template>
  <div
    aria-hidden="true"
    :class="skeletonClass"
    :style="skeletonStyle"
    v-bind="restAttrs"
  />
</template>

<script setup>
import { computed, useAttrs } from 'vue'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  rounded: {
    type: String,
    default: 'md',
    validator: (v) => ['sm', 'md', 'lg', 'xl', 'full'].includes(v),
  },
  width: {
    type: String,
    default: undefined,
  },
  height: {
    type: String,
    default: undefined,
  },
})

const attrs = useAttrs()

const ROUNDED_MAP = {
  sm: 'rounded',
  md: 'rounded-md',
  lg: 'rounded-lg',
  xl: 'rounded-xl',
  full: 'rounded-full',
}

const skeletonClass = computed(() =>
  cn(
    'animate-pulse bg-zinc-200/75 dark:bg-zinc-800/80',
    ROUNDED_MAP[props.rounded],
    attrs.class,
  ),
)

const skeletonStyle = computed(() => ({
  ...(props.width ? { width: props.width } : {}),
  ...(props.height ? { height: props.height } : {}),
}))

const restAttrs = computed(() => {
  const { class: _cls, ...rest } = attrs
  return rest
})
</script>
