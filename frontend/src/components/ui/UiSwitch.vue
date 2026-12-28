<template>
  <label
    :class="
      cn(
        'ui-switch-wrapper inline-flex items-center gap-2 select-none',
        disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer',
        $attrs.class,
      )
    "
  >
    <SwitchRoot
      :model-value="modelValue"
      :disabled="disabled"
      :aria-label="ariaLabel || label || undefined"
      :class="rootClass"
      @update:model-value="onUpdate"
    >
      <span aria-hidden="true" :class="trackClass">
        <SwitchThumb :class="thumbClass" />
      </span>
    </SwitchRoot>
    <span
      v-if="label || $slots.default"
      class="text-xs font-medium whitespace-nowrap text-zinc-700 dark:text-zinc-300"
    >
      <slot>{{ label }}</slot>
    </span>
  </label>
</template>

<script setup>
import { computed } from 'vue'
import { SwitchRoot, SwitchThumb } from 'reka-ui'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  label: {
    type: String,
    default: '',
  },
  ariaLabel: {
    type: String,
    default: '',
  },
  size: {
    type: String,
    default: 'md',
    validator: (v) => ['sm', 'md'].includes(v),
  },
})

const emit = defineEmits(['update:modelValue', 'change'])

const rootClass = computed(() =>
  cn(
    'peer relative inline-flex shrink-0 cursor-pointer items-center justify-center rounded-full focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 dark:focus-visible:ring-zinc-100/25 disabled:cursor-not-allowed',
  ),
)

const trackClass = computed(() =>
  cn(
    'inline-flex shrink-0 items-center rounded-full border-2 border-transparent transition-colors duration-150',
    props.size === 'sm' ? 'h-4.5 w-8' : 'h-5 w-9',
    props.modelValue
      ? 'bg-zinc-900 dark:bg-zinc-100'
      : 'bg-zinc-200 dark:bg-zinc-700',
  ),
)

const thumbClass = computed(() =>
  cn(
    'pointer-events-none block rounded-full bg-white shadow-sm ring-0 transition-transform duration-150 dark:bg-zinc-950',
    props.size === 'sm' ? 'h-3.5 w-3.5' : 'h-4 w-4',
    props.modelValue
      ? props.size === 'sm'
        ? 'translate-x-3.5'
        : 'translate-x-4'
      : 'translate-x-0',
  ),
)

function onUpdate(val) {
  emit('update:modelValue', val)
  emit('change', val)
}
</script>
