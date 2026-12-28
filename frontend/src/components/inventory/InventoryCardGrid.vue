<template>
  <section
    class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
    aria-label="药品库存卡片列表"
  >
    <article
      v-for="{ row, expiry, delayMs } in cardEntries"
      :key="row.id"
      :data-inventory-id="row.id"
      :style="delayMs > 0 ? { animationDelay: `${delayMs}ms` } : undefined"
      :class="
        cn(
          'group flex flex-col gap-3.5 rounded-xl border border-zinc-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(0,0,0,0.025)] transition-colors duration-150 hover:border-zinc-300 dark:border-zinc-800 dark:bg-[#111113] dark:shadow-none dark:hover:border-zinc-700',
          row.status === 'USED_UP' && 'opacity-75',
          spotlightClass(row),
        )
      "
    >
      <!-- Top Row: Title & Subtitle on Left, Single Crisp Status Badge on Right -->
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0 flex-1">
          <h2
            class="truncate text-[15px] leading-snug font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
            :title="row.medicine.name"
          >
            {{ row.medicine.name }}
          </h2>
          <p
            class="mt-0.5 truncate text-xs text-zinc-500 dark:text-zinc-400"
            :title="`${row.medicine.specification} · ${row.medicine.approval_number}`"
          >
            {{ row.medicine.specification }}
            <span v-if="row.medicine.approval_number"> · {{ row.medicine.approval_number }}</span>
          </p>
        </div>

        <UiBadge :variant="expiry.badgeVariant" dot size="sm" class="shrink-0">
          {{ expiry.label }}
        </UiBadge>
      </div>

      <!-- Quiet 2-Item Meta Row: Clickable Location + Batch -->
      <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-zinc-500 dark:text-zinc-400">
        <button
          v-if="row.location"
          type="button"
          data-touch-exempt
          class="inline-flex min-w-0 cursor-pointer items-center gap-1.5 rounded transition-colors hover:text-zinc-950 dark:hover:text-zinc-100"
          :title="`点击筛选「${row.location}」的全部药品`"
          @click="emit('filter-by', row.location)"
        >
          <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
          <span class="truncate">{{ row.location }}</span>
        </button>
        <span v-else class="inline-flex min-w-0 items-center gap-1.5">
          <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
          <span class="truncate">未填位置</span>
        </span>
        <span class="num-tabular inline-flex min-w-0 items-center gap-1.5">
          <Hash class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
          <span class="truncate">{{ row.batch_no ? `批号 ${row.batch_no}` : '未登记批号' }}</span>
        </span>
      </div>

      <!-- Subtle Monochrome Clickable Ingredient Pills (Up to 4 + +N Overflow) -->
      <div
        v-if="row.medicine.ingredients && row.medicine.ingredients.length"
        class="flex flex-wrap items-center gap-1.5"
      >
        <button
          v-for="ing in row.medicine.ingredients.slice(0, 4)"
          :key="ing.id"
          type="button"
          data-touch-exempt
          class="inline-flex max-w-full cursor-pointer items-center truncate rounded-md bg-zinc-100 px-2 py-0.5 text-[11px] font-medium text-zinc-700 transition-colors hover:bg-zinc-200/80 hover:text-zinc-950 dark:bg-zinc-800 dark:text-zinc-300 dark:hover:bg-zinc-700 dark:hover:text-zinc-50"
          :title="`点击查找药箱中所有含「${ing.name}」的药品`"
          @click="emit('filter-by', ing.name)"
        >
          {{ formatIngredientPill(ing) }}
        </button>
        <span
          v-if="row.medicine.ingredients.length > 4"
          :title="formatOverflowIngredients(row.medicine.ingredients.slice(4))"
          class="num-tabular inline-flex items-center rounded-md bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
        >
          +{{ row.medicine.ingredients.length - 4 }}
        </span>
      </div>

      <!-- Concise Dosage Guide Line for At-a-Glance Reading (controlled by Preferences) -->
      <p
        v-if="preferences.showDosageOnCards && row.medicine.dosage_guide"
        class="flex items-start gap-1.5 text-xs leading-relaxed text-zinc-500 dark:text-zinc-400"
        :title="row.medicine.dosage_guide"
      >
        <Clock class="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
        <span class="line-clamp-1">{{ row.medicine.dosage_guide }}</span>
      </p>

      <!-- Slim 4px Expiry Health Line -->
      <div class="space-y-1.5 pt-0.5">
        <div class="flex items-center justify-between text-xs">
          <span class="inline-flex items-center gap-1.5 text-zinc-500 dark:text-zinc-400">
            <Calendar class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
            <span>有效期至</span>
          </span>
          <span class="num-tabular font-medium text-zinc-700 dark:text-zinc-300">
            {{ row.expiry_date }}
          </span>
        </div>
        <div
          class="h-1 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800"
          role="progressbar"
          :aria-valuenow="expiry.progressPct"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-label="`效期进度 ${expiry.progressPct}%`"
        >
          <div
            :class="cn('h-full rounded-full transition-all duration-300', expiry.barClass)"
            :style="{ width: `${expiry.progressPct}%` }"
          />
        </div>
      </div>

      <!-- Card Footer: Stock Quantity + Consume / Edit / Delete Actions -->
      <div
        class="mt-auto flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-3.5 dark:border-zinc-800/80"
      >
        <div class="flex items-baseline gap-1 text-xs text-zinc-500 dark:text-zinc-400">
          <span>剩余</span>
          <span
            :class="
              cn(
                'num-tabular text-base font-semibold tracking-tight',
                row.quantity <= 0
                  ? 'text-zinc-400 dark:text-zinc-400'
                  : 'text-zinc-950 dark:text-zinc-50',
              )
            "
          >
            {{ row.quantity }}
          </span>
          <span>{{ row.unit || '盒' }}</span>
        </div>

        <div class="flex items-center gap-1">
          <UiButton
            variant="outline"
            size="sm"
            :disabled="isConsumeDisabled(row)"
            :loading="!!consumingIds[row.id]"
            :title="consumeDisabledReason(row)"
            :aria-label="consumeAriaLabel(row)"
            @click="emit('consume', row)"
          >
            服药 -1
          </UiButton>

          <UiButton
            variant="ghost"
            size="icon"
            class="h-8 w-8 text-zinc-500 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
            :aria-label="`检测 ${row.medicine.name} 的多药冲突`"
            title="去测多药冲突"
            :disabled="clearingExpired"
            @click="emit('check-conflict', row)"
          >
            <ShieldAlert class="h-3.5 w-3.5" aria-hidden="true" />
          </UiButton>

          <UiButton
            variant="ghost"
            size="icon"
            class="h-8 w-8 text-zinc-500 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
            :aria-label="`编辑 ${row.medicine.name}`"
            title="编辑"
            :disabled="clearingExpired"
            @click="emit('edit', row)"
          >
            <Pencil class="h-3.5 w-3.5" aria-hidden="true" />
          </UiButton>

          <UiButton
            variant="ghost"
            size="icon"
            class="h-8 w-8 text-zinc-400 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-400 dark:hover:bg-rose-950/50 dark:hover:text-rose-400"
            :aria-label="`删除 ${row.medicine.name}`"
            title="删除"
            :disabled="clearingExpired"
            @click="emit('delete', row)"
          >
            <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
          </UiButton>
        </div>
      </div>
    </article>
  </section>
</template>

<script setup>
import { computed } from 'vue'
import { Calendar, Clock, Hash, MapPin, Pencil, ShieldAlert, Trash2 } from 'lucide-vue-next'
import { cn } from '@/lib/utils'
import { getExpiryMeta } from '@/lib/expiry'
import { usePreferences } from '@/composables/usePreferences'
import { UiBadge, UiButton } from '@/components/ui'

const { preferences } = usePreferences()

const props = defineProps({
  items: {
    type: Array,
    required: true,
  },
  consumingIds: {
    type: Object,
    default: () => ({}),
  },
  updatingQtyIds: {
    type: Object,
    default: () => ({}),
  },
  clearingExpired: {
    type: Boolean,
    default: false,
  },
  highlightedIds: {
    type: Array,
    default: () => [],
  },
})

const emit = defineEmits(['consume', 'edit', 'delete', 'check-conflict', 'filter-by'])

const highlightRankMap = computed(() => {
  const map = new Map()
  props.highlightedIds.forEach((id, idx) => map.set(Number(id), idx))
  return map
})

function spotlightClass(row) {
  if (!highlightRankMap.value.has(Number(row.id))) return ''
  if (row.status === 'EXPIRED') return 'inventory-spotlight-rose'
  if (row.status === 'EXPIRING') return 'inventory-spotlight-amber'
  return 'inventory-spotlight-emerald'
}

const cardEntries = computed(() =>
  props.items.map((row) => {
    const rank = highlightRankMap.value.get(Number(row.id))
    return {
      row,
      expiry: getExpiryMeta(row),
      delayMs: rank !== undefined ? Math.min(rank, 5) * 65 : 0,
    }
  }),
)

function formatIngredientPill(ing) {
  return ing.dose_per_unit_mg ? `${ing.name} ${ing.dose_per_unit_mg}mg` : ing.name
}

function formatOverflowIngredients(list) {
  return list.map(formatIngredientPill).join('、')
}

function isConsumeDisabled(row) {
  return (
    row.quantity <= 0 ||
    row.status === 'EXPIRED' ||
    props.clearingExpired ||
    !!props.updatingQtyIds[row.id]
  )
}

function consumeDisabledReason(row) {
  if (row.status === 'EXPIRED') return '已过期药品禁止服用，请及时清理'
  if (row.quantity <= 0) return '当前库存已为 0'
  return '记录服药一次并扣减 1 份库存'
}

function consumeAriaLabel(row) {
  if (row.status === 'EXPIRED') return `${row.medicine.name} 已过期，禁止服药扣减`
  if (row.quantity <= 0) return `${row.medicine.name} 库存已为 0，无法服药扣减`
  return `记录 ${row.medicine.name} 服药一次并扣减 1 份库存`
}
</script>
