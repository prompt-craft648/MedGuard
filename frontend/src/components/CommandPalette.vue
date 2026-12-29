<template>
  <UiDialog
    :open="open"
    title="快捷搜索与命令面板"
    description="快速跳转页面、发起用药安全操作或检索标准药品库"
    max-width="580px"
    :hide-header="true"
    :body-padding="false"
    @update:open="$emit('update:open', $event)"
    @open-auto-focus="handleOpenAutoFocus"
    @close-auto-focus="handleCloseAutoFocus"
  >
    <div class="flex flex-col">
      <!-- Top Search Input (WAI-ARIA Combobox) -->
      <div class="flex items-center gap-2.5 border-b border-zinc-200/80 px-4 py-2.5 dark:border-zinc-800">
        <Search class="h-4 w-4 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
        <input
          ref="searchInputRef"
          v-model="query"
          type="text"
          role="combobox"
          aria-autocomplete="list"
          :aria-expanded="open && flatItems.length > 0 ? 'true' : 'false'"
          aria-controls="cmdk-listbox"
          :aria-activedescendant="activeOptionId"
          aria-label="搜索页面、快捷操作或标准药品库"
          placeholder="搜索页面、快捷操作或 50 种标准药品 / 有效成分..."
          class="h-7 w-full min-w-0 bg-transparent text-sm text-zinc-950 placeholder:text-zinc-400 focus:outline-none dark:text-zinc-50 dark:placeholder:text-zinc-400"
          @keydown="handleKeydown"
        />
        <button
          v-if="query"
          type="button"
          aria-label="清除搜索"
          class="inline-flex h-6 w-6 shrink-0 cursor-pointer items-center justify-center rounded-md text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
          @click="clearQuery"
        >
          <X class="h-3.5 w-3.5" aria-hidden="true" />
        </button>
        <kbd
          class="hidden shrink-0 rounded border border-zinc-200 bg-zinc-50 px-1.5 py-0.5 font-mono text-[10px] font-medium text-zinc-500 sm:inline-block dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-400"
        >
          ESC
        </kbd>
      </div>

      <!-- Live Region Announcing Result Count -->
      <div class="sr-only" role="status" aria-live="polite" aria-atomic="true">
        <template v-if="loadingCatalog">正在搜索标准药品库...</template>
        <template v-else-if="flatItems.length === 0">未找到匹配结果</template>
        <template v-else>共找到 {{ flatItems.length }} 条匹配结果</template>
      </div>

      <!-- Command List (WAI-ARIA Listbox) -->
      <div
        id="cmdk-listbox"
        ref="listRef"
        role="listbox"
        aria-label="搜索结果"
        class="max-h-[min(62dvh,420px)] overflow-y-auto overscroll-contain p-2"
      >
        <template v-if="flatItems.length === 0 && !loadingCatalog">
          <div class="flex flex-col items-center justify-center py-10 text-center">
            <Search class="mb-2 h-5 w-5 text-zinc-400" aria-hidden="true" />
            <p class="text-sm font-medium text-zinc-700 dark:text-zinc-300">
              未找到匹配结果
            </p>
            <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
              试试搜索“布洛芬”“感冒灵”“冲突检测”或“家庭成员”
            </p>
          </div>
        </template>

        <template v-else>
          <!-- Group 1: Navigation Pages -->
          <div
            v-if="filteredPages.length"
            role="group"
            aria-labelledby="cmdk-group-pages"
            class="mb-2"
          >
            <div
              id="cmdk-group-pages"
              class="px-2.5 py-1.5 text-[11px] font-medium tracking-wide text-zinc-500 dark:text-zinc-400"
            >
              页面导航
            </div>
            <button
              v-for="item in filteredPages"
              :id="`cmdk-opt-${item._index}`"
              :key="item.id"
              type="button"
              :data-cmd-index="item._index"
              role="option"
              :aria-selected="activeIndex === item._index ? 'true' : 'false'"
              :class="itemRowClass(item._index)"
              @mouseenter="activeIndex = item._index"
              @click="executeItem(item)"
            >
              <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-zinc-200/80 bg-zinc-50 text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300">
                <component :is="item.icon" class="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              <span class="min-w-0 flex-1 text-left">
                <span class="block truncate text-sm font-medium text-zinc-900 dark:text-zinc-100">
                  {{ item.title }}
                </span>
                <span class="block truncate text-xs text-zinc-500 dark:text-zinc-400">
                  {{ item.subtitle }}
                </span>
              </span>
              <ArrowRight class="h-3.5 w-3.5 shrink-0 text-zinc-400" aria-hidden="true" />
            </button>
          </div>

          <!-- Group 2: Quick Safety Actions -->
          <div
            v-if="filteredActions.length"
            role="group"
            aria-labelledby="cmdk-group-actions"
            class="mb-2"
          >
            <div
              id="cmdk-group-actions"
              class="px-2.5 py-1.5 text-[11px] font-medium tracking-wide text-zinc-500 dark:text-zinc-400"
            >
              快捷安全操作
            </div>
            <button
              v-for="item in filteredActions"
              :id="`cmdk-opt-${item._index}`"
              :key="item.id"
              type="button"
              :data-cmd-index="item._index"
              role="option"
              :aria-selected="activeIndex === item._index ? 'true' : 'false'"
              :class="itemRowClass(item._index)"
              @mouseenter="activeIndex = item._index"
              @click="executeItem(item)"
            >
              <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-zinc-200/80 bg-zinc-50 text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300">
                <component :is="item.icon" class="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              <span class="min-w-0 flex-1 text-left">
                <span class="block truncate text-sm font-medium text-zinc-900 dark:text-zinc-100">
                  {{ item.title }}
                </span>
                <span class="block truncate text-xs text-zinc-500 dark:text-zinc-400">
                  {{ item.subtitle }}
                </span>
              </span>
              <span class="shrink-0 rounded-md bg-zinc-100 px-1.5 py-0.5 text-[11px] text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400">
                {{ item.tag }}
              </span>
            </button>
          </div>

          <!-- Group 3: Medicine Catalog Search -->
          <div
            v-if="filteredMedicines.length || loadingCatalog"
            role="group"
            aria-labelledby="cmdk-group-medicines"
          >
            <div class="flex items-center justify-between px-2.5 py-1.5">
              <span
                id="cmdk-group-medicines"
                class="text-[11px] font-medium tracking-wide text-zinc-500 dark:text-zinc-400"
              >
                标准药品库{{ query.trim() ? `（匹配 ${filteredMedicines.length} 条）` : '（常用推荐）' }}
              </span>
              <span
                v-if="loadingCatalog"
                class="inline-flex items-center gap-1 text-[11px] text-zinc-500 dark:text-zinc-400"
              >
                <Loader2 class="h-3 w-3 animate-spin" aria-hidden="true" />
                加载中
              </span>
            </div>

            <div
              v-for="item in filteredMedicines"
              :id="`cmdk-opt-${item._index}`"
              :key="item.id"
              :data-cmd-index="item._index"
              role="option"
              :aria-selected="activeIndex === item._index ? 'true' : 'false'"
              :class="itemRowClass(item._index)"
              @mouseenter="activeIndex = item._index"
            >
              <button
                type="button"
                data-touch-exempt
                class="flex min-w-0 flex-1 cursor-pointer items-center gap-3 text-left focus:outline-none"
                @click="executeItem(item)"
              >
                <span class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md border border-zinc-200/80 bg-zinc-50 text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300">
                  <Pill class="h-3.5 w-3.5" aria-hidden="true" />
                </span>
                <div class="min-w-0 flex-1 text-left">
                  <div class="flex items-center gap-1.5">
                    <span class="truncate text-sm font-medium text-zinc-900 dark:text-zinc-100">
                      {{ item.medicine.name }}
                    </span>
                    <span
                      v-if="stockByMedicineId.has(item.medicine.id)"
                      class="shrink-0 rounded bg-emerald-50 px-1.5 py-0.5 text-[10px] font-medium text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300"
                    >
                      在库
                    </span>
                    <span class="hidden shrink-0 text-[11px] text-zinc-500 tabular-nums sm:inline dark:text-zinc-400">
                      {{ item.medicine.specification }}
                    </span>
                  </div>
                  <div class="mt-0.5 truncate text-xs text-zinc-500 dark:text-zinc-400">
                    {{ formatIngredients(item.medicine) }}
                  </div>
                </div>
              </button>
              <button
                v-if="stockByMedicineId.has(item.medicine.id)"
                type="button"
                data-touch-exempt
                class="shrink-0 cursor-pointer rounded-md border border-zinc-200/80 bg-white px-2 py-1 text-[11px] font-medium text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:bg-zinc-800"
                @click.stop="goToConflict(stockByMedicineId.get(item.medicine.id))"
              >
                测冲突
              </button>
              <button
                v-else
                type="button"
                data-touch-exempt
                class="shrink-0 cursor-pointer rounded-md border border-zinc-200/80 bg-white px-2 py-1 text-[11px] font-medium text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:bg-zinc-800"
                @click.stop="executeItem(item)"
              >
                去入库
              </button>
            </div>
          </div>
        </template>
      </div>

      <!-- Footer Shortcut Legend -->
      <div
        class="flex items-center justify-between border-t border-zinc-200/80 bg-zinc-50/70 px-4 py-2 text-[11px] text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400"
      >
        <div class="flex items-center gap-3">
          <span class="inline-flex items-center gap-1">
            <kbd class="rounded border border-zinc-200 bg-white px-1 py-0.5 font-mono text-[10px] dark:border-zinc-700 dark:bg-zinc-900">↑↓</kbd>
            选择
          </span>
          <span class="inline-flex items-center gap-1">
            <kbd class="rounded border border-zinc-200 bg-white px-1 py-0.5 font-mono text-[10px] dark:border-zinc-700 dark:bg-zinc-900">↵</kbd>
            确认跳转
          </span>
        </div>
        <span>点击在库药可定位，未入库药可一键入库</span>
      </div>
    </div>
  </UiDialog>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  ArrowRight,
  ClockAlert,
  LayoutDashboard,
  Loader2,
  Package,
  Pill,
  ScanBarcode,
  Search,
  Settings,
  ShieldAlert,
  Stethoscope,
  Users,
  X,
} from 'lucide-vue-next'
import { inventoryApi, medicinesApi } from '@/api'
import { cn } from '@/lib/utils'
import UiDialog from '@/components/ui/UiDialog.vue'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
})

const emit = defineEmits(['update:open', 'open-settings'])

const router = useRouter()
const searchInputRef = ref(null)
const listRef = ref(null)
const query = ref('')
const activeIndex = ref(0)

const catalog = ref([])
const stockByMedicineId = ref(new Map())
const remoteMatches = ref(null)
const loadingCatalog = ref(false)
let catalogLoaded = false
let searchTimer = null
let searchSeq = 0
let searchController = null

let previouslyFocusedEl = null
let restoredForCurrentClose = false

const PAGES = [
  {
    id: 'page-dashboard',
    type: 'route',
    title: '药箱总览看板',
    subtitle: '效期健康分、临期预警与近期安全检测态势',
    keywords: '看板 总览 首页 dashboard kpi 仪表盘',
    to: '/',
    icon: LayoutDashboard,
  },
  {
    id: 'page-inventory',
    type: 'route',
    title: '药箱库存与扫码入库',
    subtitle: '条码识别、OCR 建档、服药扣减与效期追踪',
    keywords: '库存 药箱 入库 扫码 ocr 条码 过期 临期 inventory',
    to: '/inventory',
    icon: Package,
  },
  {
    id: 'page-conflict',
    type: 'route',
    title: '多药冲突安全检测',
    subtitle: '四阶确定性规则引擎校验成分叠加与 DDI 风险',
    keywords: '冲突 安全 检测 规则引擎 ddi 相互作用 重复用药 conflict',
    to: '/conflict',
    icon: ShieldAlert,
  },
  {
    id: 'page-symptom',
    type: 'route',
    title: '按症状找可用药',
    subtitle: '智能同义词匹配并自动拦截过期与禁忌药品',
    keywords: '症状 找药 发烧 感冒 咳嗽 头痛 推荐 symptom',
    to: '/symptom',
    icon: Stethoscope,
  },
  {
    id: 'page-members',
    type: 'route',
    title: '家庭成员健康档案',
    subtitle: '管理过敏史、慢病史与儿童/老人用药防护',
    keywords: '成员 家人 过敏 慢病 档案 老人 儿童 members',
    to: '/members',
    icon: Users,
  },
]

const QUICK_ACTIONS = [
  {
    id: 'action-conflict',
    type: 'route',
    title: '发起多药成分冲突检测',
    subtitle: '立即选择家庭成员与待服药品运行四阶规则引擎',
    keywords: '冲突 检测 联合用药 双硫仑 对乙酰氨基酚',
    to: '/conflict',
    tag: '安全检测',
    icon: ShieldAlert,
  },
  {
    id: 'action-symptom',
    type: 'route',
    title: '按症状快速查可用药',
    subtitle: '按发烧、头痛、胃痛等症状筛选安全库存药品',
    keywords: '发烧 找药 症状 止痛 退烧',
    to: '/symptom',
    tag: '症状找药',
    icon: Stethoscope,
  },
  {
    id: 'action-scan',
    type: 'route',
    title: '打开药箱扫码 / OCR 入库',
    subtitle: '扫描 69 开头条形码或拍摄药盒快速入库',
    keywords: '扫码 入库 拍照 ocr 条形码',
    to: { path: '/inventory', query: { action: 'add' } },
    tag: '快捷入库',
    icon: ScanBarcode,
  },
  {
    id: 'action-expired',
    type: 'route',
    title: '排查药箱过期与临期药品',
    subtitle: '进入库存清单核查需及时清理的药品',
    keywords: '过期 临期 清理 效期',
    to: { path: '/inventory', query: { status: 'EXPIRED', spotlight: 'EXPIRED' } },
    tag: '效期管理',
    icon: ClockAlert,
  },
  {
    id: 'action-settings',
    type: 'settings',
    title: '打开系统偏好设置',
    subtitle: '配置浅/深色主题、超大字号、默认成员、常用位置与导出清单',
    keywords: '设置 偏好 主题 暗黑 大字 导出 settings preferences',
    tag: '偏好设置',
    icon: Settings,
  },
]

function matchesQuery(text, q) {
  if (!q) return true
  return text.toLowerCase().includes(q)
}

const normalizedQuery = computed(() => query.value.trim().toLowerCase())

const matchedPagesRaw = computed(() => {
  const q = normalizedQuery.value
  return PAGES.filter((p) =>
    matchesQuery(`${p.title} ${p.subtitle} ${p.keywords}`, q),
  )
})

const matchedActionsRaw = computed(() => {
  const q = normalizedQuery.value
  return QUICK_ACTIONS.filter((a) =>
    matchesQuery(`${a.title} ${a.subtitle} ${a.keywords}`, q),
  )
})

const matchedMedicinesRaw = computed(() => {
  const q = normalizedQuery.value
  let source = catalog.value
  if (q && remoteMatches.value !== null) {
    source = remoteMatches.value
  } else if (q) {
    source = catalog.value.filter((med) => {
      const ingText = (med.ingredients || []).map((i) => i.name).join(' ')
      const haystack = `${med.name || ''} ${med.generic_name || ''} ${med.indications || ''} ${med.approval_number || ''} ${ingText}`
      return matchesQuery(haystack, q)
    })
  }
  const limit = q ? 12 : 6
  return source.slice(0, limit).map((med) => ({
    id: `med-${med.id}`,
    type: 'medicine',
    medicine: med,
  }))
})

const indexedGroups = computed(() => {
  let cursor = 0
  const pages = matchedPagesRaw.value.map((item) => ({ ...item, _index: cursor++ }))
  const actions = matchedActionsRaw.value.map((item) => ({ ...item, _index: cursor++ }))
  const medicines = matchedMedicinesRaw.value.map((item) => ({ ...item, _index: cursor++ }))
  return {
    pages,
    actions,
    medicines,
    flat: [...pages, ...actions, ...medicines],
  }
})

const filteredPages = computed(() => indexedGroups.value.pages)
const filteredActions = computed(() => indexedGroups.value.actions)
const filteredMedicines = computed(() => indexedGroups.value.medicines)
const flatItems = computed(() => indexedGroups.value.flat)

const activeOptionId = computed(() =>
  flatItems.value.length > 0 && activeIndex.value >= 0 && activeIndex.value < flatItems.value.length
    ? `cmdk-opt-${activeIndex.value}`
    : undefined,
)

function itemRowClass(index) {
  return cn(
    'flex w-full cursor-pointer items-center gap-3 rounded-lg px-2.5 py-2 transition-colors duration-100',
    activeIndex.value === index
      ? 'bg-zinc-100 dark:bg-zinc-800/80'
      : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/60',
  )
}

function formatIngredients(med) {
  const list = med?.ingredients || []
  if (!list.length) return med?.generic_name || med?.indications || '标准家庭常用药品'
  return list
    .slice(0, 3)
    .map((ing) => `${ing.name}${ing.dose_per_unit_mg ? ` ${ing.dose_per_unit_mg}mg` : ''}`)
    .join(' · ')
}

function findFallbackTrigger() {
  if (typeof document === 'undefined') return null
  const triggers = document.querySelectorAll('[data-command-trigger]')
  for (const el of triggers) {
    if (el instanceof HTMLElement && el.isConnected && el.offsetParent !== null) {
      return el
    }
  }
  return null
}

function captureFocusBeforeOpen() {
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

function restoreFocusAfterClose() {
  if (typeof document !== 'undefined' && document.querySelector('[role="dialog"][data-state="open"]')) {
    return false
  }
  const target =
    previouslyFocusedEl && previouslyFocusedEl.isConnected
      ? previouslyFocusedEl
      : findFallbackTrigger()
  if (target && typeof target.focus === 'function') {
    target.focus({ preventScroll: true })
    return true
  }
  return false
}

function handleOpenAutoFocus(event) {
  event.preventDefault()
  nextTick(() => {
    searchInputRef.value?.focus()
  })
}

function handleCloseAutoFocus(event) {
  event.preventDefault()
  if (
    typeof document !== 'undefined' &&
    (!restoredForCurrentClose ||
      !document.activeElement ||
      document.activeElement === document.body ||
      document.activeElement === document.documentElement)
  ) {
    restoreFocusAfterClose()
  }
  previouslyFocusedEl = null
  restoredForCurrentClose = false
}

async function ensureCatalogLoaded() {
  // Always refresh stock map on open so "在库 / 去入库" status is live
  inventoryApi
    .list()
    .then((rows) => {
      const next = new Map()
      if (Array.isArray(rows)) {
        for (const r of rows) {
          if (r?.medicine?.id && !next.has(r.medicine.id)) {
            next.set(r.medicine.id, r.id)
          }
        }
      }
      stockByMedicineId.value = next
    })
    .catch(() => {})

  if (catalogLoaded || loadingCatalog.value) return
  loadingCatalog.value = true
  try {
    const data = await medicinesApi.list()
    catalog.value = Array.isArray(data) ? data : []
    catalogLoaded = true
  } catch {
    // Keep silent if backend is momentarily offline
  } finally {
    loadingCatalog.value = false
  }
}

function clearQuery() {
  query.value = ''
  searchInputRef.value?.focus()
}

function close() {
  emit('update:open', false)
}

function executeItem(item) {
  if (!item) return
  if (item.type === 'route') {
    router.push(item.to)
    close()
    return
  }
  if (item.type === 'settings') {
    close()
    emit('open-settings')
    return
  }
  if (item.type === 'medicine') {
    const stockId = stockByMedicineId.value.get(item.medicine.id)
    if (stockId) {
      router.push({ path: '/inventory', query: { highlight: String(stockId) } })
    } else {
      router.push({ path: '/inventory', query: { action: 'add', medicine_id: String(item.medicine.id) } })
    }
    close()
  }
}

function goToConflict(inventoryItemId = null) {
  if (inventoryItemId) {
    router.push({ path: '/conflict', query: { item_id: String(inventoryItemId) } })
  } else {
    router.push('/conflict')
  }
  close()
}

function scrollActiveIntoView() {
  nextTick(() => {
    const el = listRef.value?.querySelector(`[data-cmd-index="${activeIndex.value}"]`)
    if (el && typeof el.scrollIntoView === 'function') {
      el.scrollIntoView({ block: 'nearest' })
    }
  })
}

function handleKeydown(event) {
  const count = flatItems.value.length
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (!count) return
    activeIndex.value = (activeIndex.value + 1) % count
    scrollActiveIntoView()
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (!count) return
    activeIndex.value = (activeIndex.value - 1 + count) % count
    scrollActiveIntoView()
  } else if (event.key === 'Enter') {
    event.preventDefault()
    if (count && flatItems.value[activeIndex.value]) {
      executeItem(flatItems.value[activeIndex.value])
    }
  }
}

watch(
  () => props.open,
  (isOpen, wasOpen) => {
    if (isOpen && !wasOpen) {
      restoredForCurrentClose = false
      captureFocusBeforeOpen()
      query.value = ''
      remoteMatches.value = null
      activeIndex.value = 0
      ensureCatalogLoaded()
      nextTick(() => {
        searchInputRef.value?.focus()
      })
    } else if (!isOpen && wasOpen) {
      if (searchTimer) {
        clearTimeout(searchTimer)
        searchTimer = null
      }
      if (searchController) {
        searchController.abort()
        searchController = null
      }
      nextTick(() => {
        if (!props.open && !restoredForCurrentClose) {
          restoredForCurrentClose = restoreFocusAfterClose()
        }
      })
    }
  },
  { flush: 'sync' },
)

watch(query, (val) => {
  activeIndex.value = 0
  if (searchTimer) {
    clearTimeout(searchTimer)
    searchTimer = null
  }
  if (searchController) {
    searchController.abort()
    searchController = null
  }
  const trimmed = val.trim()
  if (!trimmed) {
    remoteMatches.value = null
    return
  }
  searchTimer = setTimeout(async () => {
    const seq = ++searchSeq
    const controller = typeof AbortController !== 'undefined' ? new AbortController() : null
    searchController = controller
    loadingCatalog.value = true
    try {
      const data = await medicinesApi.list(trimmed, controller ? { signal: controller.signal } : {})
      if (seq === searchSeq && props.open) {
        remoteMatches.value = Array.isArray(data) ? data : []
      }
    } catch {
      if (seq === searchSeq && !controller?.signal?.aborted) {
        remoteMatches.value = null
      }
    } finally {
      if (seq === searchSeq) {
        loadingCatalog.value = false
        if (searchController === controller) {
          searchController = null
        }
      }
    }
  }, 180)
})

onBeforeUnmount(() => {
  if (searchTimer) {
    clearTimeout(searchTimer)
    searchTimer = null
  }
  if (searchController) {
    searchController.abort()
    searchController = null
  }
})
</script>
