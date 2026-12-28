<template>
  <UiSheet
    :open="open"
    side="right"
    width="440px"
    title="系统偏好设置"
    description="自定义外观主题、适老阅读、药箱展示与默认操作习惯，实时自动保存"
    @update:open="$emit('update:open', $event)"
  >
    <div class="space-y-6">
      <!-- Section 1: Appearance & Accessibility -->
      <section class="space-y-4" aria-labelledby="settings-appearance-heading">
        <div class="flex items-center gap-2">
          <Sparkles class="h-4 w-4 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
          <h3
            id="settings-appearance-heading"
            class="text-xs font-semibold tracking-wide text-zinc-500 uppercase dark:text-zinc-400"
          >
            外观与适老阅读
          </h3>
        </div>

        <!-- Theme 3-Way Segmented Control -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-zinc-800 dark:text-zinc-200">主题外观</span>
            <span class="text-zinc-500 dark:text-zinc-400">{{ themeHint }}</span>
          </div>
          <div
            role="radiogroup"
            aria-label="选择主题外观"
            class="grid grid-cols-3 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
          >
            <button
              v-for="opt in THEME_OPTIONS"
              :key="opt.value"
              type="button"
              role="radio"
              :aria-checked="preferences.themeMode === opt.value"
              :class="segmentBtnClass(preferences.themeMode === opt.value)"
              @click="preferences.themeMode = opt.value"
            >
              <component :is="opt.icon" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>{{ opt.label }}</span>
            </button>
          </div>
        </div>

        <!-- Font Scale 3-Way Segmented Control -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-zinc-800 dark:text-zinc-200">阅读字号与触控</span>
            <span class="num-tabular text-zinc-500 dark:text-zinc-400">{{ fontHint }}</span>
          </div>
          <div
            role="radiogroup"
            aria-label="选择阅读字号"
            class="grid grid-cols-3 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
          >
            <button
              v-for="opt in FONT_OPTIONS"
              :key="opt.value"
              type="button"
              role="radio"
              :aria-checked="preferences.fontScale === opt.value"
              :class="segmentBtnClass(preferences.fontScale === opt.value)"
              @click="preferences.fontScale = opt.value"
            >
              <span>{{ opt.label }}</span>
            </button>
          </div>
        </div>

        <!-- Spotlight & Motion Switches -->
        <div
          class="divide-y divide-zinc-100 rounded-xl border border-zinc-200/80 bg-white dark:divide-zinc-800/80 dark:border-zinc-800 dark:bg-zinc-900/50"
        >
          <div class="flex items-center justify-between gap-3 px-3.5 py-3">
            <div class="min-w-0">
              <div class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                跳转定位聚光高亮
              </div>
              <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                从看板或搜索跳到药品时，先变色突出约 2 秒再淡回正常
              </p>
            </div>
            <UiSwitch v-model="preferences.spotlightEnabled" aria-label="跳转定位聚光高亮" />
          </div>

          <div class="flex items-center justify-between gap-3 px-3.5 py-3">
            <div class="min-w-0">
              <div class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                减弱界面动效
              </div>
              <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                减少页面过渡与弹跳动画，观感更沉稳省眼
              </p>
            </div>
            <UiSwitch v-model="preferences.reduceMotion" aria-label="减弱界面动效" />
          </div>
        </div>
      </section>

      <hr class="border-zinc-200/70 dark:border-zinc-800" />

      <!-- Section 2: Cabinet Display & Workflow Defaults -->
      <section class="space-y-4" aria-labelledby="settings-workflow-heading">
        <div class="flex items-center gap-2">
          <SlidersHorizontal class="h-4 w-4 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
          <h3
            id="settings-workflow-heading"
            class="text-xs font-semibold tracking-wide text-zinc-500 uppercase dark:text-zinc-400"
          >
            药箱展示与默认习惯
          </h3>
        </div>

        <!-- Inventory Default View -->
        <div class="space-y-2">
          <span class="block text-xs font-medium text-zinc-800 dark:text-zinc-200">
            库存默认展示方式
          </span>
          <div
            role="radiogroup"
            aria-label="选择库存默认展示方式"
            class="grid grid-cols-2 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
          >
            <button
              type="button"
              role="radio"
              :aria-checked="preferences.inventoryView === 'card'"
              :class="segmentBtnClass(preferences.inventoryView === 'card')"
              @click="preferences.inventoryView = 'card'"
            >
              <LayoutGrid class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>卡片视图</span>
            </button>
            <button
              type="button"
              role="radio"
              :aria-checked="preferences.inventoryView === 'table'"
              :class="segmentBtnClass(preferences.inventoryView === 'table')"
              @click="preferences.inventoryView = 'table'"
            >
              <List class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>表格视图</span>
            </button>
          </div>
        </div>

        <!-- Default Add Mode -->
        <div class="space-y-2">
          <span class="block text-xs font-medium text-zinc-800 dark:text-zinc-200">
            入库弹窗默认入口
          </span>
          <div
            role="radiogroup"
            aria-label="选择入库弹窗默认入口"
            class="grid grid-cols-3 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/80 p-1 dark:border-zinc-800 dark:bg-zinc-900/80"
          >
            <button
              v-for="opt in ADD_MODE_OPTIONS"
              :key="opt.value"
              type="button"
              role="radio"
              :aria-checked="preferences.defaultAddMode === opt.value"
              :class="segmentBtnClass(preferences.defaultAddMode === opt.value)"
              @click="preferences.defaultAddMode = opt.value"
            >
              <component :is="opt.icon" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>{{ opt.label }}</span>
            </button>
          </div>
        </div>

        <!-- Default Member Selector -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-zinc-800 dark:text-zinc-200">常用默认用药人</span>
            <span class="text-zinc-500 dark:text-zinc-400">冲突检测与找药默认选中</span>
          </div>
          <div class="flex flex-wrap gap-1.5" role="radiogroup" aria-label="选择常用默认用药人">
            <button
              type="button"
              role="radio"
              :aria-checked="preferences.defaultMemberId === null"
              :class="pillClass(preferences.defaultMemberId === null)"
              @click="preferences.defaultMemberId = null"
            >
              不限成员
            </button>
            <button
              v-for="m in members"
              :key="m.id"
              type="button"
              role="radio"
              :aria-checked="preferences.defaultMemberId === m.id"
              :class="pillClass(preferences.defaultMemberId === m.id)"
              @click="preferences.defaultMemberId = m.id"
            >
              {{ m.name }}
            </button>
          </div>
        </div>

        <!-- Default Storage Location -->
        <div class="space-y-2">
          <div class="flex items-center justify-between text-xs">
            <span class="font-medium text-zinc-800 dark:text-zinc-200">默认存放位置</span>
            <span class="text-zinc-500 dark:text-zinc-400">新增入库时自动预填</span>
          </div>
          <div class="flex flex-wrap gap-1.5" role="radiogroup" aria-label="选择默认存放位置">
            <button
              v-for="loc in LOCATION_PRESETS"
              :key="loc"
              type="button"
              role="radio"
              :aria-checked="preferences.defaultLocation === loc"
              :class="pillClass(preferences.defaultLocation === loc)"
              @click="preferences.defaultLocation = loc"
            >
              {{ loc }}
            </button>
          </div>
        </div>

        <!-- Display Detail Switches -->
        <div
          class="divide-y divide-zinc-100 rounded-xl border border-zinc-200/80 bg-white dark:divide-zinc-800/80 dark:border-zinc-800 dark:bg-zinc-900/50"
        >
          <div class="flex items-center justify-between gap-3 px-3.5 py-3">
            <div class="min-w-0">
              <div class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                库存卡片显示用法用量
              </div>
              <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                在药品卡上展示 1 行服用说明，免去翻找纸质说明书
              </p>
            </div>
            <UiSwitch v-model="preferences.showDosageOnCards" aria-label="库存卡片显示用法用量" />
          </div>

          <div class="flex items-center justify-between gap-3 px-3.5 py-3">
            <div class="min-w-0">
              <div class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                顶栏显示引擎响应耗时
              </div>
              <p class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                展示四阶规则引擎最近一次响应毫秒数（如 1.7ms）
              </p>
            </div>
            <UiSwitch v-model="preferences.showLatencyPill" aria-label="顶栏显示引擎响应耗时" />
          </div>
        </div>
      </section>

      <hr class="border-zinc-200/70 dark:border-zinc-800" />

      <!-- Section 3: Data Export & Reset -->
      <section class="space-y-3" aria-labelledby="settings-tools-heading">
        <div class="flex items-center gap-2">
          <Download class="h-4 w-4 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
          <h3
            id="settings-tools-heading"
            class="text-xs font-semibold tracking-wide text-zinc-500 uppercase dark:text-zinc-400"
          >
            清单导出与重置
          </h3>
        </div>

        <div class="flex flex-col gap-2 sm:flex-row">
          <UiButton
            variant="outline"
            size="md"
            class="flex-1 justify-center"
            :loading="exporting"
            @click="exportInventoryCsv"
          >
            <Download class="h-4 w-4" aria-hidden="true" />
            <span>导出家庭药箱清单 (CSV)</span>
          </UiButton>
        </div>
        <p class="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
          导出 UTF-8 表格文件，可直接用 Excel / WPS 打开，方便打印贴在药箱上或就医时向医生出示。
        </p>
      </section>
    </div>

    <template #footer>
      <div class="flex w-full items-center justify-between gap-2">
        <UiButton variant="ghost" size="sm" @click="handleReset">
          <RotateCcw class="h-3.5 w-3.5" aria-hidden="true" />
          <span>恢复默认设置</span>
        </UiButton>
        <UiButton variant="default" size="sm" @click="$emit('update:open', false)">
          完成
        </UiButton>
      </div>
    </template>
  </UiSheet>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { toast } from 'vue-sonner'
import {
  Camera,
  Download,
  FileEdit,
  LayoutGrid,
  List,
  Monitor,
  Moon,
  RotateCcw,
  ScanBarcode,
  SlidersHorizontal,
  Sparkles,
  Sun,
} from 'lucide-vue-next'
import { extractApiError, inventoryApi, membersApi } from '@/api'
import { formatDaysLeftText } from '@/lib/expiry'
import { usePreferences } from '@/composables/usePreferences'
import { UiButton, UiSheet, UiSwitch } from '@/components/ui'

const props = defineProps({
  open: {
    type: Boolean,
    default: false,
  },
})

defineEmits(['update:open'])

const { preferences, isDark, resetPreferences } = usePreferences()

const members = ref([])
const exporting = ref(false)

const THEME_OPTIONS = [
  { value: 'light', label: '浅色', icon: Sun },
  { value: 'dark', label: '深色', icon: Moon },
  { value: 'system', label: '跟随系统', icon: Monitor },
]

const FONT_OPTIONS = [
  { value: 'normal', label: '标准' },
  { value: 'large', label: '适老大字' },
  { value: 'xlarge', label: '超大字号' },
]

const ADD_MODE_OPTIONS = [
  { value: 'barcode', label: '条码扫码', icon: ScanBarcode },
  { value: 'ocr', label: 'OCR 拍照', icon: Camera },
  { value: 'manual', label: '手动录入', icon: FileEdit },
]

const LOCATION_PRESETS = ['客厅药箱', '卧室抽屉', '老人床头柜', '儿童专用层', '玄关抽屉']

const themeHint = computed(() => {
  if (preferences.themeMode === 'system') {
    return isDark.value ? '已随系统切换深色' : '已随系统切换浅色'
  }
  return preferences.themeMode === 'dark' ? '深邃黑曜石护眼' : '纯净临床浅色'
})

const fontHint = computed(() => {
  if (preferences.fontScale === 'xlarge') return '20px · 44px 触控'
  if (preferences.fontScale === 'large') return '18.5px · 44px 触控'
  return '16px · 标准密度'
})

function segmentBtnClass(active) {
  return [
    'inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-lg px-2 py-1.5 text-xs font-medium transition-all duration-150',
    active
      ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
      : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
  ]
}

function pillClass(active) {
  return [
    'inline-flex cursor-pointer items-center rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors',
    active
      ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
      : 'border-zinc-200/80 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
  ]
}

async function loadMembersForPicker() {
  try {
    const list = await membersApi.list()
    members.value = Array.isArray(list) ? list : []
    if (
      preferences.defaultMemberId !== null &&
      !members.value.some((m) => m.id === preferences.defaultMemberId)
    ) {
      preferences.defaultMemberId = null
    }
  } catch {
    // Non-blocking
  }
}

watch(
  () => props.open,
  (isOpen) => {
    if (isOpen) loadMembersForPicker()
  },
)

function csvEscape(val) {
  const s = String(val ?? '').replace(/\r?\n/g, ' ')
  if (/[",]/.test(s)) return `"${s.replace(/"/g, '""')}"`
  return s
}

async function exportInventoryCsv() {
  if (exporting.value) return
  exporting.value = true
  try {
    const list = await inventoryApi.list()
    const rows = Array.isArray(list) ? list : []
    const headers = [
      '药品名称',
      '规格',
      '有效成分',
      '存放位置',
      '批号',
      '余量',
      '单位',
      '有效期至',
      '效期状态',
      '用法用量',
    ]
    const lines = [headers.map(csvEscape).join(',')]
    for (const item of rows) {
      const med = item.medicine || {}
      const ings = (med.ingredients || [])
        .map((i) => (i.dose_per_unit_mg ? `${i.name}(${i.dose_per_unit_mg}mg)` : i.name))
        .join(' / ')
      lines.push(
        [
          med.name || '',
          med.specification || '',
          ings,
          item.location || '',
          item.batch_no || '',
          item.quantity ?? '',
          item.unit || '盒',
          item.expiry_date || '',
          formatDaysLeftText(item.days_left, item.status),
          med.dosage_guide || '',
        ]
          .map(csvEscape)
          .join(','),
      )
    }
    const blob = new Blob(['\uFEFF' + lines.join('\r\n')], { type: 'text/csv;charset=utf-8;' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    const dateStr = new Date().toISOString().slice(0, 10)
    a.href = url
    a.download = `MedGuard-家庭药箱清单-${dateStr}.csv`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
    toast.success(`已导出 ${rows.length} 条药箱库存清单`)
  } catch (err) {
    toast.error(extractApiError(err, '导出药箱清单失败，请检查后端连接'))
  } finally {
    exporting.value = false
  }
}

function handleReset() {
  resetPreferences()
  toast.success('已恢复全部默认偏好设置')
}
</script>
