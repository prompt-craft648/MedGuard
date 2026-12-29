<template>
  <div class="space-y-5">
    <!-- Top Compact Toolbar -->
    <section class="space-y-3" aria-label="库存筛选与操作栏">
      <!-- Row 1: Search Input + Primary Actions -->
      <div class="flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <UiInput
          v-model="searchText"
          placeholder="搜索药品名、有效成分、分类、位置或批号..."
          clearable
          class="h-10 w-full sm:flex-1"
          aria-label="搜索药箱库存"
        >
          <template #prefix><Search class="h-4 w-4" aria-hidden="true" /></template>
        </UiInput>

        <div class="flex shrink-0 items-center gap-2">
          <UiButton
            v-if="expiredItems.length > 0"
            variant="outline"
            size="lg"
            :disabled="clearingExpired"
            class="shrink-0 border-rose-200/90 text-rose-600 hover:border-rose-300 hover:bg-rose-50 hover:text-rose-700 dark:border-rose-900/70 dark:bg-[#111113] dark:text-rose-400 dark:hover:border-rose-800 dark:hover:bg-rose-950/50"
            @click="openBatchClearDialog"
          >
            <Trash2 class="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>清理过期</span>
            <span class="num-tabular">({{ expiredItems.length }})</span>
          </UiButton>

          <UiButton variant="default" size="lg" class="flex-1 sm:flex-none" @click="openAddDialog">
            <Plus class="h-4 w-4 shrink-0" aria-hidden="true" />
            <span>扫码 / 入库</span>
          </UiButton>
        </div>
      </div>

      <!-- Row 2: Segmented Status Tabs + Card/Table View Toggle -->
      <div class="flex items-center justify-between gap-2">
        <div
          role="tablist"
          aria-label="按效期状态筛选"
          class="no-scrollbar flex min-w-0 items-center gap-1 overflow-x-auto rounded-lg border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
        >
          <button
            v-for="tab in statusTabs"
            :key="tab.value || 'ALL'"
            type="button"
            role="tab"
            :aria-selected="statusFilter === tab.value"
            :class="cn(
              'inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-md px-2.5 py-1.5 text-xs font-medium whitespace-nowrap transition-all duration-150',
              statusFilter === tab.value
                ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
            )"
            @click="statusFilter = tab.value"
          >
            <span>{{ tab.label }}</span>
            <span
              :class="cn(
                'num-tabular rounded px-1 py-0.5 text-[11px] leading-none',
                statusFilter === tab.value ? tab.activeCountClass : tab.idleCountClass,
              )"
            >
              {{ tab.count }}
            </span>
          </button>
        </div>

        <div class="flex shrink-0 items-center gap-2">
          <span
            v-if="loading && hasLoadedOnce"
            class="hidden items-center gap-1 text-xs text-zinc-500 sm:inline-flex dark:text-zinc-400"
            aria-live="polite"
          >
            <Loader2 class="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
            <span>更新中</span>
          </span>

          <div
            role="group"
            aria-label="库存展示视图切换"
            class="inline-flex shrink-0 items-center rounded-lg border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
          >
            <button
              type="button"
              aria-label="卡片视图"
              title="卡片视图"
              :aria-pressed="viewMode === 'card'"
              :class="cn(
                'inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md transition-all duration-150',
                viewMode === 'card'
                  ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100',
              )"
              @click="setViewMode('card')"
            >
              <LayoutGrid class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <button
              type="button"
              aria-label="表格视图"
              title="表格视图"
              :aria-pressed="viewMode === 'table'"
              :class="cn(
                'inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-md transition-all duration-150',
                viewMode === 'table'
                  ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100',
              )"
              @click="setViewMode('table')"
            >
              <List class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        </div>
      </div>
      <!-- Active Search Indicator Strip -->
      <div
        v-if="searchText.trim()"
        class="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-zinc-200/80 bg-zinc-50/80 px-3 py-1.5 text-xs text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300"
      >
        <span>
          正在筛选关键词「<strong class="font-semibold text-zinc-950 dark:text-zinc-50">{{ searchText.trim() }}</strong>」，共匹配
          <strong class="num-tabular font-semibold text-zinc-950 dark:text-zinc-50">{{ items.length }}</strong> 盒
        </span>
        <button
          type="button"
          data-touch-exempt
          class="cursor-pointer font-medium text-zinc-500 underline-offset-2 hover:text-zinc-950 hover:underline dark:text-zinc-400 dark:hover:text-zinc-100"
          @click="searchText = ''"
        >
          清除关键词
        </button>
      </div>
    </section>

    <!-- Error State with Retry -->
    <UiCard v-if="loadError && !loading" padding="md">
      <div class="flex flex-col items-center justify-between gap-3 sm:flex-row">
        <div class="flex items-center gap-3 text-sm text-zinc-700 dark:text-zinc-300">
          <AlertTriangle class="h-4.5 w-4.5 shrink-0 text-amber-600 dark:text-amber-400" />
          <span>{{ loadError }}</span>
        </div>
        <UiButton variant="outline" size="sm" @click="loadInventory">
          <RefreshCw class="h-3.5 w-3.5" />
          <span>重新加载</span>
        </UiButton>
      </div>
    </UiCard>

    <!-- Initial Loading Skeleton -->
    <div
      v-else-if="loading && !hasLoadedOnce"
      class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
      aria-busy="true"
      aria-label="正在加载药箱库存"
    >
      <div
        v-for="idx in 6"
        :key="idx"
        class="flex flex-col gap-4 rounded-xl border border-zinc-200/80 bg-white p-5 dark:border-zinc-800 dark:bg-[#111113]"
      >
        <div class="flex items-start justify-between gap-3">
          <div class="flex-1 space-y-2">
            <UiSkeleton class="h-4.5 w-2/3" />
            <UiSkeleton class="h-3 w-1/2" />
          </div>
          <UiSkeleton class="h-6 w-20" rounded="md" />
        </div>
        <div class="flex gap-3"><UiSkeleton class="h-3.5 w-20" /><UiSkeleton class="h-3.5 w-24" /></div>
        <div class="flex gap-1.5"><UiSkeleton class="h-5 w-24" /><UiSkeleton class="h-5 w-20" /></div>
        <div class="space-y-1.5"><UiSkeleton class="h-3 w-full" /><UiSkeleton class="h-1 w-full" rounded="full" /></div>
        <div class="flex items-center justify-between border-t border-zinc-100 pt-3.5 dark:border-zinc-800">
          <UiSkeleton class="h-5 w-16" />
          <div class="flex gap-2"><UiSkeleton class="h-8 w-20" rounded="lg" /><UiSkeleton class="h-8 w-8" rounded="lg" /></div>
        </div>
      </div>
    </div>

    <!-- Empty State -->
    <UiCard v-else-if="items.length === 0" padding="none">
      <UiEmptyState
        :icon="hasActiveFilters ? Search : Package"
        :title="hasActiveFilters ? '未找到匹配的库存药品' : '家庭药箱暂无库存记录'"
        :description="
          hasActiveFilters
            ? '试试更换关键词，或切换回全部效期状态查看完整药箱库存。'
            : '点击下方按钮扫描 69 条形码、拍照 OCR 识别或手动添加第一盒药品。'
        "
      >
        <template #action>
          <UiButton v-if="hasActiveFilters" variant="outline" size="sm" @click="resetFilters">清空筛选条件</UiButton>
          <UiButton variant="default" size="sm" @click="openAddDialog">
            <Plus class="h-4 w-4" />
            <span>扫码 / 入库</span>
          </UiButton>
        </template>
      </UiEmptyState>
    </UiCard>

    <!-- Card View -->
    <InventoryCardGrid
      v-else-if="viewMode === 'card'"
      :items="items"
      :consuming-ids="consumingIds"
      :updating-qty-ids="updatingQtyIds"
      :clearing-expired="clearingExpired"
      :highlighted-ids="highlightedIds"
      @consume="consumeOne"
      @edit="openEditDialog"
      @delete="openDeleteDialog"
      @check-conflict="goToConflict"
      @filter-by="applyQuickFilter"
    />

    <!-- Desktop Hairline Table Mode -->
    <UiCard v-else padding="none" class="overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full min-w-[760px] border-collapse text-left text-sm">
          <thead>
            <tr class="border-b border-zinc-200/80 bg-zinc-50/70 text-xs font-medium text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400">
              <th scope="col" class="px-5 py-3 font-medium">药品与成分</th>
              <th scope="col" class="w-36 px-4 py-3 font-medium">存放位置</th>
              <th scope="col" class="w-36 px-4 py-3 font-medium">余量</th>
              <th scope="col" class="w-48 px-4 py-3 font-medium">效期状态</th>
              <th scope="col" class="w-44 px-5 py-3 text-right font-medium">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-zinc-100 dark:divide-zinc-800/80">
            <tr
              v-for="{ row, expiry, delayMs } in tableRows"
              :key="row.id"
              :data-inventory-id="row.id"
              :style="delayMs > 0 ? { animationDelay: `${delayMs}ms` } : undefined"
              :class="cn('transition-colors hover:bg-zinc-50/80 dark:hover:bg-zinc-900/40', row.status === 'USED_UP' && 'opacity-70', tableSpotlightClass(row))"
            >
              <td class="px-5 py-3.5 align-top">
                <div class="font-semibold text-zinc-950 dark:text-zinc-50">{{ row.medicine.name }}</div>
                <div class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                  {{ row.medicine.specification }}
                  <span v-if="row.medicine.approval_number"> · {{ row.medicine.approval_number }}</span>
                </div>
                <div v-if="row.medicine.ingredients?.length" class="mt-2 flex flex-wrap items-center gap-1">
                  <span
                    v-for="ing in row.medicine.ingredients.slice(0, 3)"
                    :key="ing.id"
                    class="inline-flex items-center rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
                  >
                    {{ formatIngredientPill(ing) }}
                  </span>
                  <span
                    v-if="row.medicine.ingredients.length > 3"
                    :title="row.medicine.ingredients.slice(3).map(formatIngredientPill).join('、')"
                    class="num-tabular inline-flex items-center rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
                  >
                    +{{ row.medicine.ingredients.length - 3 }}
                  </span>
                </div>
              </td>

              <td class="px-4 py-3.5 align-top">
                <div class="inline-flex items-center gap-1.5 text-sm text-zinc-700 dark:text-zinc-300">
                  <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                  <span>{{ row.location || '未填位置' }}</span>
                </div>
                <div v-if="row.batch_no" class="num-tabular mt-1 text-xs text-zinc-500 dark:text-zinc-400">
                  批号 {{ row.batch_no }}
                </div>
              </td>

              <td class="px-4 py-3.5 align-top">
                <div class="inline-flex items-center gap-1.5">
                  <div class="inline-flex items-center rounded-lg border border-zinc-200/90 bg-white dark:border-zinc-800 dark:bg-zinc-900">
                    <button
                      type="button"
                      aria-label="减少库存数量"
                      :disabled="row.quantity <= 0 || clearingExpired || !!updatingQtyIds[row.id] || !!consumingIds[row.id]"
                      class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-l-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900 disabled:pointer-events-none disabled:opacity-40 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
                      @click="updateQty(row, Math.max(0, row.quantity - 1))"
                    >
                      <Minus class="h-3 w-3" aria-hidden="true" />
                    </button>
                    <span class="num-tabular min-w-[2rem] text-center text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                      {{ row.quantity }}
                    </span>
                    <button
                      type="button"
                      aria-label="增加库存数量"
                      :disabled="row.quantity >= 99 || clearingExpired || !!updatingQtyIds[row.id] || !!consumingIds[row.id]"
                      class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-r-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900 disabled:pointer-events-none disabled:opacity-40 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
                      @click="updateQty(row, Math.min(99, row.quantity + 1))"
                    >
                      <Plus class="h-3 w-3" aria-hidden="true" />
                    </button>
                  </div>
                  <span class="text-xs text-zinc-500 dark:text-zinc-400">{{ row.unit || '盒' }}</span>
                </div>
              </td>

              <td class="px-4 py-3.5 align-top">
                <div class="space-y-1.5">
                  <UiBadge :variant="expiry.badgeVariant" dot size="sm">{{ expiry.label }}</UiBadge>
                  <div class="num-tabular text-xs text-zinc-500 dark:text-zinc-400">有效期至 {{ row.expiry_date }}</div>
                  <div class="h-1 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800">
                    <div :class="cn('h-full rounded-full transition-all duration-300', expiry.barClass)" :style="{ width: `${expiry.progressPct}%` }" />
                  </div>
                </div>
              </td>

              <td class="px-5 py-3.5 text-right align-top">
                <div class="inline-flex items-center justify-end gap-1">
                  <UiButton
                    variant="outline"
                    size="sm"
                    :disabled="isConsumeDisabled(row)"
                    :loading="!!consumingIds[row.id]"
                    :title="consumeDisabledReason(row)"
                    :aria-label="consumeAriaLabel(row)"
                    @click="consumeOne(row)"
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
                    @click="goToConflict(row)"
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
                    @click="openEditDialog(row)"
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
                    @click="openDeleteDialog(row)"
                  >
                    <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
                  </UiButton>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </UiCard>

    <!-- Batch-Clear Expired Confirm Dialog -->
    <UiConfirmDialog
      v-model:open="batchClearOpen"
      title="清理所有过期药品"
      :description="`确认一键清理以下 ${expiredItems.length} 条已过期库存记录？清理后无法撤销。`"
      confirm-text="确认清理"
      cancel-text="取消"
      destructive
      :loading="clearingExpired"
      @confirm="confirmBatchClearExpired"
    >
      <div
        v-if="expiredItems.length"
        class="max-h-56 divide-y divide-zinc-100 overflow-y-auto rounded-lg border border-zinc-200/80 bg-zinc-50/70 dark:divide-zinc-800 dark:border-zinc-800 dark:bg-zinc-900/50"
      >
        <div v-for="item in expiredItems" :key="item.id" class="flex items-start justify-between gap-3 px-3 py-2.5 text-xs">
          <div class="min-w-0 flex-1">
            <div class="truncate font-medium text-zinc-900 dark:text-zinc-100">{{ item.medicine.name }}</div>
            <div class="mt-0.5 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">
              <span class="inline-flex items-center gap-1">
                <MapPin class="h-3 w-3 shrink-0" aria-hidden="true" />
                {{ item.location || '未填位置' }}
              </span>
              <span v-if="item.batch_no" class="num-tabular">批号 {{ item.batch_no }}</span>
            </div>
          </div>
          <div class="shrink-0 text-right">
            <div class="num-tabular font-medium text-rose-600 dark:text-rose-400">{{ item.expiry_date }}</div>
            <div class="num-tabular text-[11px] text-zinc-500 dark:text-zinc-400">
              {{ formatDaysLeftText(item.days_left, item.status) }}
            </div>
          </div>
        </div>
      </div>
    </UiConfirmDialog>

    <!-- Single-Item Delete Confirm Dialog -->
    <UiConfirmDialog
      v-model:open="deleteDialogOpen"
      title="删除库存记录"
      :description="deleteTarget ? `确认从药箱中移除「${deleteTarget.medicine.name}」吗？此操作无法撤销。` : '确认删除该库存记录吗？'"
      confirm-text="确认删除"
      cancel-text="取消"
      destructive
      :loading="deletingItem"
      @confirm="confirmDeleteItem"
    >
      <div
        v-if="deleteTarget"
        class="rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-3 py-2 text-xs text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400"
      >
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span>存放位置：{{ deleteTarget.location || '未填位置' }}</span>
          <span class="num-tabular">有效期至 {{ deleteTarget.expiry_date }}</span>
        </div>
      </div>
    </UiConfirmDialog>

    <!-- Multi-Mode Add / Edit Medicine Dialog -->
    <InventoryAddDialog
      v-model:open="dialogOpen"
      :editing-item="editingItem"
      :initial-medicine-id="initialAddMedicineId"
      :catalog="catalog"
      :inventory-items="allItems"
      @saved="handleDialogSaved"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  AlertTriangle, LayoutGrid, List, Loader2, MapPin, Minus,
  Package, Pencil, Plus, RefreshCw, Search, ShieldAlert, Trash2,
} from 'lucide-vue-next'
import { extractApiError, inventoryApi, medicinesApi } from '@/api'
import { cn } from '@/lib/utils'
import { formatDaysLeftText, getExpiryMeta } from '@/lib/expiry'
import { usePreferences } from '@/composables/usePreferences'
import InventoryAddDialog from '@/components/inventory/InventoryAddDialog.vue'
import InventoryCardGrid from '@/components/inventory/InventoryCardGrid.vue'
import {
  UiBadge, UiButton, UiCard, UiConfirmDialog, UiEmptyState, UiInput, UiSkeleton,
} from '@/components/ui'

const VALID_STATUSES = ['', 'NORMAL', 'EXPIRING', 'EXPIRED']
const route = useRoute()
const router = useRouter()
const { preferences } = usePreferences()

const loading = ref(false)
const hasLoadedOnce = ref(false)
const loadError = ref('')
const allItems = ref([])
const catalog = ref([])
const statusFilter = ref('')
const searchText = ref('')
const highlightedIds = ref([])
const pendingHighlightId = ref(null)
const pendingSpotlight = ref('')
const pendingOpenAdd = ref(false)
const pendingAddMedicineId = ref(null)
const initialAddMedicineId = ref(null)
const consumingIds = reactive({})
const updatingQtyIds = reactive({})
const batchClearOpen = ref(false)
const clearingExpired = ref(false)
const deleteDialogOpen = ref(false)
const deleteTarget = ref(null)
const deletingItem = ref(false)
const dialogOpen = ref(false)
const editingItem = ref(null)

let inventoryRequest = 0
let activeAbortController = null
let highlightTimer = null
let scrollRetryTimer = null

function initialViewMode() {
  if (typeof window !== 'undefined' && window.innerWidth <= 768) return 'card'
  return preferences.inventoryView === 'table' ? 'table' : 'card'
}

const viewMode = ref(initialViewMode())
const userToggledView = ref(false)

function setViewMode(mode) {
  userToggledView.value = true
  viewMode.value = mode
  preferences.inventoryView = mode
}

watch(
  () => preferences.inventoryView,
  (nextMode) => {
    if (nextMode === 'card' || nextMode === 'table') {
      viewMode.value = nextMode
    }
  },
)

function handleViewportResize() {
  if (typeof window !== 'undefined' && window.innerWidth <= 768 && !userToggledView.value) {
    viewMode.value = 'card'
  }
}

const statusCounts = computed(() => {
  let normal = 0
  let expiring = 0
  let expired = 0
  for (const item of allItems.value) {
    if (item.status === 'NORMAL') normal++
    else if (item.status === 'EXPIRING') expiring++
    else if (item.status === 'EXPIRED') expired++
  }
  return { all: allItems.value.length, NORMAL: normal, EXPIRING: expiring, EXPIRED: expired }
})

const expiredItems = computed(() => allItems.value.filter((item) => item.status === 'EXPIRED'))

const items = computed(() => {
  const status = statusFilter.value
  const kw = searchText.value.trim().toLowerCase()
  return allItems.value.filter((item) => {
    if (status && item.status !== status) return false
    if (!kw) return true
    const med = item.medicine || {}
    const fields = [
      med.name, med.generic_name, med.specification, med.approval_number,
      med.barcode, item.location, item.batch_no,
    ]
    if (fields.some((f) => (f || '').toLowerCase().includes(kw))) return true
    if ((med.symptoms || []).some((s) => String(s).toLowerCase().includes(kw))) return true
    return (med.ingredients || []).some(
      (ing) => (ing.name || '').toLowerCase().includes(kw) || (ing.category || '').toLowerCase().includes(kw),
    )
  })
})

const highlightRankMap = computed(() => {
  const map = new Map()
  highlightedIds.value.forEach((id, idx) => map.set(Number(id), idx))
  return map
})

const tableRows = computed(() =>
  items.value.map((row) => {
    const rank = highlightRankMap.value.get(Number(row.id))
    return {
      row,
      expiry: getExpiryMeta(row),
      delayMs: rank !== undefined ? Math.min(rank, 5) * 65 : 0,
    }
  }),
)

const statusTabs = computed(() => [
  {
    value: '',
    label: '全部',
    count: statusCounts.value.all,
    activeCountClass: 'bg-zinc-100 text-zinc-700 dark:bg-zinc-700 dark:text-zinc-200',
    idleCountClass: 'text-zinc-500 dark:text-zinc-400',
  },
  {
    value: 'NORMAL',
    label: '正常',
    count: statusCounts.value.NORMAL,
    activeCountClass: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300',
    idleCountClass: 'text-zinc-500 dark:text-zinc-400',
  },
  {
    value: 'EXPIRING',
    label: '临期',
    count: statusCounts.value.EXPIRING,
    activeCountClass: 'bg-amber-50 text-amber-700 dark:bg-amber-950/70 dark:text-amber-300',
    idleCountClass: statusCounts.value.EXPIRING > 0 ? 'text-amber-600 dark:text-amber-400' : 'text-zinc-500 dark:text-zinc-400',
  },
  {
    value: 'EXPIRED',
    label: '已过期',
    count: statusCounts.value.EXPIRED,
    activeCountClass: 'bg-rose-50 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300',
    idleCountClass: statusCounts.value.EXPIRED > 0 ? 'text-rose-600 dark:text-rose-400' : 'text-zinc-500 dark:text-zinc-400',
  },
])

const hasActiveFilters = computed(() => Boolean(statusFilter.value || searchText.value.trim()))

function formatIngredientPill(ing) {
  return ing.dose_per_unit_mg ? `${ing.name} ${ing.dose_per_unit_mg}mg` : ing.name
}

function tableSpotlightClass(row) {
  if (!highlightRankMap.value.has(Number(row.id))) return ''
  if (row.status === 'EXPIRED') return 'inventory-row-spotlight-rose'
  if (row.status === 'EXPIRING') return 'inventory-row-spotlight-amber'
  return 'inventory-row-spotlight-emerald'
}

function stripTransientQueryKeys(keys) {
  const hasAny = keys.some((k) => route.query[k] !== undefined)
  if (!hasAny) return
  const nextQuery = { ...route.query }
  for (const k of keys) delete nextQuery[k]
  router.replace({ path: route.path, query: nextQuery }).catch(() => {})
}

function scrollToInventoryCard(targetId, instant = false) {
  if (typeof document === 'undefined' || !targetId) return
  const el = document.querySelector(`[data-inventory-id="${targetId}"]`)
  if (!el) return
  const rect = el.getBoundingClientRect()
  const headerOffset = 84
  const targetTop = Math.max(0, window.scrollY + rect.top - headerOffset)
  window.scrollTo({
    top: targetTop,
    behavior: instant || preferences.reduceMotion ? 'auto' : 'smooth',
  })
}

async function runSpotlightAnimation(ids, scrollTargetId = null) {
  if (!ids.length) return
  if (highlightTimer) {
    clearTimeout(highlightTimer)
    highlightTimer = null
  }
  if (scrollRetryTimer) {
    clearTimeout(scrollRetryTimer)
    scrollRetryTimer = null
  }

  const targetId = scrollTargetId ?? ids[0]
  const performScroll = () => {
    scrollToInventoryCard(targetId)
    // Re-settle after route page-fade transition finishes on mobile browsers
    scrollRetryTimer = setTimeout(() => {
      scrollToInventoryCard(targetId)
      scrollRetryTimer = null
    }, 240)
  }

  if (!preferences.spotlightEnabled) {
    await nextTick()
    requestAnimationFrame(performScroll)
    return
  }

  // Reset briefly so re-triggering replays the CSS keyframe cleanly
  highlightedIds.value = []
  await nextTick()
  highlightedIds.value = ids
  await nextTick()
  requestAnimationFrame(performScroll)

  const maxStagger = Math.min(ids.length - 1, 5) * 65
  highlightTimer = setTimeout(() => {
    highlightedIds.value = []
    highlightTimer = null
  }, 2350 + maxStagger)
}

async function activateHighlight(rawId) {
  const id = Number(rawId)
  if (!Number.isInteger(id) || id <= 0) return

  if (!hasLoadedOnce.value) {
    pendingHighlightId.value = id
    return
  }

  pendingHighlightId.value = null
  const exists = allItems.value.some((item) => Number(item.id) === id)
  stripTransientQueryKeys(['highlight'])
  if (!exists) return

  const targetInFiltered = items.value.some((item) => Number(item.id) === id)
  if (!targetInFiltered) {
    statusFilter.value = ''
    searchText.value = ''
  }

  await runSpotlightAnimation([id], id)
}

async function activateGroupSpotlight(mode) {
  const normalized = String(mode || '').toUpperCase()
  if (!normalized) return

  if (!hasLoadedOnce.value) {
    pendingSpotlight.value = normalized
    return
  }

  pendingSpotlight.value = ''
  stripTransientQueryKeys(['spotlight'])
  await nextTick()

  const targets =
    normalized === 'ALL'
      ? items.value
      : items.value.filter((item) => item.status === normalized)

  if (!targets.length) return
  await runSpotlightAnimation(
    targets.map((item) => item.id),
    targets[0].id,
  )
}

function goToConflict(row) {
  router.push({ path: '/conflict', query: { item_id: String(row.id) } })
}

function applyQuickFilter(keyword) {
  if (!keyword) return
  statusFilter.value = ''
  searchText.value = keyword
  nextTick(() => {
    const matched = items.value.map((item) => item.id)
    if (matched.length) runSpotlightAnimation(matched, matched[0])
  })
}

function isConsumeDisabled(row) {
  return row.quantity <= 0 || row.status === 'EXPIRED' || clearingExpired.value || !!updatingQtyIds[row.id]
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

function isAbortError(err) {
  return err?.code === 'ERR_CANCELED' || err?.name === 'AbortError' || err?.name === 'CanceledError'
}

// Single Fetch with AbortController — zero redundant API round-trips on search or tab switch
async function loadInventory() {
  if (activeAbortController) activeAbortController.abort()
  const controller = new AbortController()
  activeAbortController = controller
  const request = ++inventoryRequest
  loading.value = true
  loadError.value = ''

  try {
    const records = await inventoryApi.list({}, { signal: controller.signal })
    if (request !== inventoryRequest) return
    allItems.value = Array.isArray(records) ? records : []
    hasLoadedOnce.value = true
    if (pendingHighlightId.value !== null) {
      activateHighlight(pendingHighlightId.value)
    } else if (pendingSpotlight.value) {
      activateGroupSpotlight(pendingSpotlight.value)
    }
    if (pendingOpenAdd.value) {
      const prefillId = pendingAddMedicineId.value
      pendingOpenAdd.value = false
      pendingAddMedicineId.value = null
      stripTransientQueryKeys(['action', 'medicine_id'])
      openAddDialog(prefillId)
    }
  } catch (err) {
    if (isAbortError(err) || request !== inventoryRequest) return
    loadError.value = extractApiError(err, '无法加载药箱库存，请确认后端服务运行正常后重试。')
  } finally {
    if (request === inventoryRequest) {
      loading.value = false
      if (activeAbortController === controller) activeAbortController = null
    }
  }
}

async function loadCatalog() {
  try {
    const list = await medicinesApi.list()
    catalog.value = Array.isArray(list) ? list : []
  } catch {
    // Non-blocking: catalog retries when dialog opens
  }
}

function resetFilters() {
  statusFilter.value = ''
  searchText.value = ''
}

async function updateQty(row, nextVal) {
  if (nextVal === null || nextVal === undefined || nextVal === row.quantity) return
  if (updatingQtyIds[row.id] || clearingExpired.value) return
  updatingQtyIds[row.id] = true
  try {
    await inventoryApi.update(row.id, { quantity: Math.max(0, Math.min(99, Number(nextVal))) })
    await loadInventory()
  } catch (err) {
    toast.error(extractApiError(err, '库存数量更新失败，请重试'))
  } finally {
    delete updatingQtyIds[row.id]
  }
}

async function consumeOne(row) {
  if (clearingExpired.value || consumingIds[row.id]) return
  if (row.status === 'EXPIRED') {
    toast.warning('该药品已过期，请勿服用并及时清理')
    return
  }
  if (row.quantity <= 0) {
    toast.warning('该药品库存已为 0')
    return
  }
  consumingIds[row.id] = true
  try {
    let updated
    try {
      updated = await inventoryApi.consume(row.id)
    } catch (err) {
      const code = err?.response?.status
      if (code === 405 || code === 501) {
        updated = await inventoryApi.update(row.id, { quantity: Math.max(0, row.quantity - 1) })
      } else {
        throw err
      }
    }
    const remaining = updated?.quantity ?? Math.max(0, row.quantity - 1)
    if (remaining === 0) toast.info(`已服药 -1：「${row.medicine.name}」已用完`)
    else toast.success(`已服药 -1：「${row.medicine.name}」剩余 ${remaining} ${row.unit || '盒'}`)
    await loadInventory()
  } catch (err) {
    const code = err?.response?.status
    if (code === 400 || code === 409 || code === 422) {
      toast.warning(extractApiError(err, '当前库存状态不允许扣减，列表已同步'))
      await loadInventory()
    } else {
      toast.error(extractApiError(err, '服药扣减失败，请重试'))
    }
  } finally {
    delete consumingIds[row.id]
  }
}

function openBatchClearDialog() {
  if (!expiredItems.value.length) {
    toast.info('药箱中没有已过期的库存记录')
    return
  }
  batchClearOpen.value = true
}

async function confirmBatchClearExpired() {
  if (clearingExpired.value) return
  clearingExpired.value = true
  try {
    const res = await inventoryApi.batchClearExpired()
    const count = res?.deleted_count ?? 0
    if (count > 0) toast.success(`已清理 ${count} 条过期药品记录`)
    else toast.info('药箱中已无待清理的过期药品')
    batchClearOpen.value = false
    await loadInventory()
  } catch (err) {
    toast.error(extractApiError(err, '批量清理过期药品失败，请重试'))
  } finally {
    clearingExpired.value = false
  }
}

function openDeleteDialog(row) {
  deleteTarget.value = row
  deleteDialogOpen.value = true
}

async function confirmDeleteItem() {
  if (!deleteTarget.value || deletingItem.value) return
  deletingItem.value = true
  const target = deleteTarget.value
  try {
    await inventoryApi.remove(target.id)
    toast.success(`已移除「${target.medicine.name}」`)
    deleteDialogOpen.value = false
    deleteTarget.value = null
    await loadInventory()
  } catch (err) {
    toast.error(extractApiError(err, '删除失败，请重试'))
  } finally {
    deletingItem.value = false
  }
}

function openAddDialog(prefillMedicineId = null) {
  editingItem.value = null
  const numericId = Number(prefillMedicineId)
  initialAddMedicineId.value = Number.isInteger(numericId) && numericId > 0 ? numericId : null
  if (!catalog.value.length) loadCatalog()
  dialogOpen.value = true
}

function openEditDialog(row) {
  editingItem.value = row
  initialAddMedicineId.value = null
  dialogOpen.value = true
}

async function handleDialogSaved() {
  try {
    await loadInventory()
  } catch {
    toast.warning('保存成功，但库存列表刷新失败，请手动重试')
  }
}

function applyRouteQuery(query, allowClear = false) {
  if (typeof query.q === 'string' || allowClear) {
    const nextQ = typeof query.q === 'string' ? query.q : ''
    if (searchText.value !== nextQ) searchText.value = nextQ
  }
  if (typeof query.status === 'string' || allowClear) {
    const normalized = typeof query.status === 'string' ? query.status.toUpperCase() : ''
    const target = VALID_STATUSES.includes(normalized) ? normalized : ''
    if (statusFilter.value !== target) statusFilter.value = target
  }
  if (query.highlight !== undefined && query.highlight !== null && String(query.highlight).trim() !== '') {
    activateHighlight(query.highlight)
  } else if (query.spotlight !== undefined && query.spotlight !== null && String(query.spotlight).trim() !== '') {
    activateGroupSpotlight(query.spotlight)
  }
  if (query.action === 'add') {
    const medId = Number(query.medicine_id)
    const validMedId = Number.isInteger(medId) && medId > 0 ? medId : null
    if (hasLoadedOnce.value) {
      stripTransientQueryKeys(['action', 'medicine_id'])
      openAddDialog(validMedId)
    } else {
      pendingOpenAdd.value = true
      pendingAddMedicineId.value = validMedId
    }
  }
}

watch(
  () => [route.query.q, route.query.status, route.query.highlight, route.query.spotlight, route.query.action, route.query.medicine_id],
  () => applyRouteQuery(route.query, true),
)

onMounted(() => {
  if (typeof window !== 'undefined') window.addEventListener('resize', handleViewportResize)
  applyRouteQuery(route.query)
  loadInventory()
  loadCatalog()
})

onBeforeUnmount(() => {
  if (highlightTimer) {
    clearTimeout(highlightTimer)
    highlightTimer = null
  }
  if (scrollRetryTimer) {
    clearTimeout(scrollRetryTimer)
    scrollRetryTimer = null
  }
  if (activeAbortController) {
    activeAbortController.abort()
    activeAbortController = null
  }
  if (typeof window !== 'undefined') window.removeEventListener('resize', handleViewportResize)
})
</script>

<style scoped>
.no-scrollbar {
  scrollbar-width: none;
}
.no-scrollbar::-webkit-scrollbar {
  display: none;
}
</style>
