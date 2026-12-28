<template>
  <UiDialog
    :open="open"
    :title="title"
    max-width="440px"
    :closable="!loading"
    @update:open="handleOpenChange"
  >
    <div class="flex items-start gap-3.5">
      <div
        :class="
          cn(
            'mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-full border',
            destructive
              ? 'border-rose-200/80 bg-rose-50 text-rose-600 dark:border-rose-900/60 dark:bg-rose-950/50 dark:text-rose-400'
              : 'border-amber-200/80 bg-amber-50 text-amber-600 dark:border-amber-900/60 dark:bg-amber-950/50 dark:text-amber-400',
          )
        "
      >
        <AlertTriangle class="h-4.5 w-4.5" />
      </div>

      <div class="min-w-0 flex-1 space-y-2 text-sm text-zinc-600 dark:text-zinc-300">
        <p v-if="description" class="leading-relaxed">
          {{ description }}
        </p>
        <slot />
      </div>
    </div>

    <template #footer>
      <UiButton
        variant="outline"
        size="md"
        :disabled="loading"
        @click="onCancel"
      >
        {{ cancelText }}
      </UiButton>
      <UiButton
        :variant="destructive ? 'destructive' : 'default'"
        size="md"
        :loading="loading"
        @click="onConfirm"
      >
        {{ confirmText }}
      </UiButton>
    </template>
  </UiDialog>
</template>

<script setup>
import { AlertTriangle } from 'lucide-vue-next'
import { cn } from '@/lib/utils'
import UiDialog from './UiDialog.vue'
import UiButton from './UiButton.vue'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
  title: {
    type: String,
    default: '确认操作',
  },
  description: {
    type: String,
    default: '',
  },
  confirmText: {
    type: String,
    default: '确认',
  },
  cancelText: {
    type: String,
    default: '取消',
  },
  destructive: {
    type: Boolean,
    default: false,
  },
  loading: {
    type: Boolean,
    default: false,
  },
  autoClose: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:open', 'confirm', 'cancel'])

function handleOpenChange(val) {
  emit('update:open', val)
  if (!val) emit('cancel')
}

function onCancel() {
  emit('update:open', false)
  emit('cancel')
}

function onConfirm() {
  emit('confirm')
  if (props.autoClose) {
    emit('update:open', false)
  }
}
</script>
