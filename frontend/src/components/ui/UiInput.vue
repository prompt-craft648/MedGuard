<template>
  <div :class="wrapperClass">
    <span
      v-if="$slots.prefix"
      class="pointer-events-none flex shrink-0 items-center pl-3 text-zinc-400 dark:text-zinc-400"
    >
      <slot name="prefix" />
    </span>

    <input
      ref="inputRef"
      :id="id"
      :type="type"
      :value="modelValue"
      :placeholder="placeholder"
      :disabled="disabled"
      :autocomplete="autocomplete"
      :maxlength="maxlength"
      :min="min"
      :max="max"
      :class="inputClass"
      v-bind="restAttrs"
      @input="onInput"
      @keydown.enter="$emit('enter', $event)"
      @focus="$emit('focus', $event)"
      @blur="$emit('blur', $event)"
    />

    <button
      v-if="showClear"
      type="button"
      aria-label="清空输入"
      class="ui-input-clear mr-1.5 inline-flex h-6 w-6 shrink-0 cursor-pointer items-center justify-center rounded-md text-zinc-400 transition-colors hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
      @click="clearValue"
    >
      <X class="h-3.5 w-3.5" />
    </button>

    <span
      v-if="$slots.suffix"
      class="flex shrink-0 items-center pr-3 text-zinc-400 dark:text-zinc-400"
    >
      <slot name="suffix" />
    </span>
  </div>
</template>

<script setup>
import { computed, ref, useAttrs, useSlots } from 'vue'
import { X } from 'lucide-vue-next'
import { cn } from '@/lib/utils'

defineOptions({ inheritAttrs: false })

const props = defineProps({
  modelValue: {
    type: [String, Number],
    default: '',
  },
  placeholder: {
    type: String,
    default: '',
  },
  type: {
    type: String,
    default: 'text',
  },
  clearable: {
    type: Boolean,
    default: false,
  },
  disabled: {
    type: Boolean,
    default: false,
  },
  id: {
    type: String,
    default: undefined,
  },
  autocomplete: {
    type: String,
    default: 'off',
  },
  maxlength: {
    type: [String, Number],
    default: undefined,
  },
  min: {
    type: [String, Number],
    default: undefined,
  },
  max: {
    type: [String, Number],
    default: undefined,
  },
})

const emit = defineEmits(['update:modelValue', 'clear', 'enter', 'focus', 'blur'])

const attrs = useAttrs()
const slots = useSlots()
const inputRef = ref(null)

const showClear = computed(
  () =>
    props.clearable &&
    !props.disabled &&
    props.modelValue !== '' &&
    props.modelValue !== null &&
    props.modelValue !== undefined,
)

const wrapperClass = computed(() =>
  cn(
    'ui-input-wrapper flex h-9 w-full items-center rounded-lg border border-zinc-200 bg-white text-sm text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.02)] transition-all duration-150 focus-within:border-zinc-400 focus-within:ring-2 focus-within:ring-zinc-900/10 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:focus-within:border-zinc-600 dark:focus-within:ring-zinc-100/10',
    props.disabled && 'cursor-not-allowed opacity-55 bg-zinc-50 dark:bg-zinc-900',
    attrs.class,
  ),
)

const inputClass = computed(() =>
  cn(
    'h-full w-full min-w-0 bg-transparent text-sm text-zinc-950 placeholder:text-zinc-400 focus:outline-none disabled:cursor-not-allowed dark:text-zinc-50 dark:placeholder:text-zinc-400',
    slots.prefix ? 'pl-2' : 'pl-3',
    showClear.value || slots.suffix ? 'pr-1.5' : 'pr-3',
  ),
)

const restAttrs = computed(() => {
  const { class: _cls, ...rest } = attrs
  return rest
})

function onInput(event) {
  const raw = event.target.value
  const val = props.type === 'number' && raw !== '' ? Number(raw) : raw
  emit('update:modelValue', val)
}

function clearValue() {
  emit('update:modelValue', '')
  emit('clear')
  inputRef.value?.focus()
}

defineExpose({
  focus: () => inputRef.value?.focus(),
  blur: () => inputRef.value?.blur(),
  inputRef,
})
</script>
