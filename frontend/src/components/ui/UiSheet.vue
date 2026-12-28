<template>
  <DialogRoot :open="open" @update:open="handleOpenChange">
    <DialogPortal>
      <DialogOverlay
        class="ui-overlay fixed inset-0 z-50 bg-zinc-950/45 backdrop-blur-[2px]"
      />
      <DialogContent
        :class="sheetClass"
        :style="{ width: `min(94vw, ${width})` }"
        @open-auto-focus="onOpenAutoFocus"
        @close-auto-focus="onCloseAutoFocus"
        @pointer-down-outside="onInteractOutside"
        @interact-outside="onInteractOutside"
        @escape-key-down="onEscapeKeyDown"
      >
        <div
          v-if="!hideHeader"
          class="flex shrink-0 items-start justify-between gap-4 border-b border-zinc-200/80 px-5 py-4 dark:border-zinc-800"
        >
          <div class="min-w-0 flex-1">
            <slot name="header">
              <DialogTitle
                v-if="title"
                class="text-base font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
              >
                {{ title }}
              </DialogTitle>
              <VisuallyHidden v-else>
                <DialogTitle>侧边抽屉</DialogTitle>
              </VisuallyHidden>

              <DialogDescription
                v-if="description"
                class="mt-1 text-sm text-zinc-500 dark:text-zinc-400"
              >
                {{ description }}
              </DialogDescription>
              <VisuallyHidden v-else>
                <DialogDescription>{{ title || '抽屉面板内容' }}</DialogDescription>
              </VisuallyHidden>
            </slot>
          </div>

          <DialogClose
            v-if="closable"
            aria-label="关闭抽屉"
            class="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-zinc-400 transition-colors hover:bg-zinc-100 hover:text-zinc-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
          >
            <X class="h-4 w-4" />
          </DialogClose>
        </div>

        <template v-else>
          <VisuallyHidden>
            <DialogTitle>{{ title || '侧边导航' }}</DialogTitle>
            <DialogDescription>{{ description || title || '抽屉面板内容' }}</DialogDescription>
          </VisuallyHidden>
        </template>

        <div :class="bodyClass">
          <slot />
        </div>

        <div
          v-if="$slots.footer"
          class="flex shrink-0 items-center justify-end gap-2.5 border-t border-zinc-200/80 bg-zinc-50/60 px-5 py-3.5 dark:border-zinc-800 dark:bg-zinc-900/40"
        >
          <slot name="footer" />
        </div>
      </DialogContent>
    </DialogPortal>
  </DialogRoot>
</template>

<script setup>
import { computed, nextTick, watch } from 'vue'
import {
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogOverlay,
  DialogPortal,
  DialogRoot,
  DialogTitle,
  VisuallyHidden,
} from 'reka-ui'
import { X } from 'lucide-vue-next'
import { cn } from '@/lib/utils'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  side: {
    type: String,
    default: 'right',
    validator: (v) => ['right', 'left'].includes(v),
  },
  title: {
    type: String,
    default: '',
  },
  description: {
    type: String,
    default: '',
  },
  width: {
    type: String,
    default: '480px',
  },
  hideHeader: {
    type: Boolean,
    default: false,
  },
  bodyPadding: {
    type: Boolean,
    default: true,
  },
  closable: {
    type: Boolean,
    default: true,
  },
  contentClass: {
    type: String,
    default: '',
  },
})

const emit = defineEmits(['update:open', 'close', 'openAutoFocus', 'closeAutoFocus'])

let previouslyFocusedEl = null
let restoredForCurrentClose = false

function captureTriggerFocus() {
  if (typeof document === 'undefined') return
  const active = document.activeElement
  if (
    active &&
    active !== document.body &&
    active !== document.documentElement &&
    active instanceof HTMLElement
  ) {
    previouslyFocusedEl = active
  } else {
    previouslyFocusedEl = null
  }
}

function restoreTriggerFocus() {
  if (typeof document !== 'undefined' && document.querySelector('[role="dialog"][data-state="open"]')) {
    return false
  }
  const target = previouslyFocusedEl
  if (target && target.isConnected && typeof target.focus === 'function') {
    target.focus({ preventScroll: true })
    return true
  }
  return false
}

watch(
  () => props.open,
  (isOpen, wasOpen) => {
    if (isOpen && !wasOpen) {
      restoredForCurrentClose = false
      captureTriggerFocus()
    } else if (!isOpen && wasOpen) {
      nextTick(() => {
        if (!props.open && !restoredForCurrentClose) {
          restoredForCurrentClose = restoreTriggerFocus()
        }
      })
    }
  },
  { immediate: true, flush: 'sync' },
)

const sheetClass = computed(() =>
  cn(
    'fixed inset-y-0 z-50 flex h-full flex-col bg-white text-zinc-950 shadow-2xl focus:outline-none dark:bg-[#111113] dark:text-zinc-50',
    props.side === 'right'
      ? 'ui-sheet-right right-0 border-l border-zinc-200 dark:border-zinc-800'
      : 'ui-sheet-left left-0 border-r border-zinc-200 dark:border-zinc-800',
    props.contentClass,
  ),
)

const bodyClass = computed(() =>
  cn('flex-1 overflow-y-auto overscroll-contain', props.bodyPadding && 'px-5 py-4'),
)

function handleOpenChange(nextOpen) {
  if (!nextOpen && !props.closable) return
  emit('update:open', nextOpen)
  if (!nextOpen) {
    emit('close')
  }
}

function onOpenAutoFocus(event) {
  emit('openAutoFocus', event)
}

function onCloseAutoFocus(event) {
  emit('closeAutoFocus', event)
  if (event.defaultPrevented) {
    previouslyFocusedEl = null
    restoredForCurrentClose = false
    return
  }
  event.preventDefault()
  if (
    typeof document !== 'undefined' &&
    (!restoredForCurrentClose ||
      !document.activeElement ||
      document.activeElement === document.body ||
      document.activeElement === document.documentElement)
  ) {
    restoreTriggerFocus()
  }
  previouslyFocusedEl = null
  restoredForCurrentClose = false
}

function onInteractOutside(event) {
  if (!props.closable) event.preventDefault()
}

function onEscapeKeyDown(event) {
  if (!props.closable) event.preventDefault()
}
</script>
