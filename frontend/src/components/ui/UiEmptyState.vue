<template>
  <div
    :class="
      cn(
        'flex flex-col items-center justify-center text-center',
        compact ? 'px-4 py-8' : 'px-6 py-12',
        $attrs.class,
      )
    "
  >
    <div
      class="mb-3.5 flex h-11 w-11 items-center justify-center rounded-full border border-zinc-200/80 bg-zinc-50 text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-400"
    >
      <slot name="icon">
        <component :is="icon" class="h-5 w-5" aria-hidden="true" />
      </slot>
    </div>

    <h3 class="text-sm font-semibold text-zinc-900 dark:text-zinc-100">
      {{ title }}
    </h3>

    <p
      v-if="description"
      class="mt-1 max-w-sm text-xs leading-relaxed text-zinc-500 dark:text-zinc-400"
    >
      {{ description }}
    </p>

    <slot />

    <div v-if="$slots.action" class="mt-4 flex flex-wrap items-center justify-center gap-2">
      <slot name="action" />
    </div>
  </div>
</template>

<script setup>
import { Inbox } from 'lucide-vue-next'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

defineProps({
  title: {
    type: String,
    default: '暂无内容',
  },
  description: {
    type: String,
    default: '',
  },
  icon: {
    type: [Object, Function],
    default: () => Inbox,
  },
  compact: {
    type: Boolean,
    default: false,
  },
})
</script>
