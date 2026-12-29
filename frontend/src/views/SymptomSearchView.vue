<template>
  <div class="space-y-5">
    <!-- Hero Search Card -->
    <UiCard padding="md" class="space-y-4">
      <!-- 1. Tactile Horizontal Member Switcher Strip -->
      <div class="space-y-2.5">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <span class="text-xs font-medium text-zinc-600 dark:text-zinc-400">
            选择用药成员 · 自动过滤个体过敏与慢病禁忌
          </span>
          <span v-if="membersLoading" class="text-xs text-zinc-400 dark:text-zinc-400">
            加载成员档案中…
          </span>
        </div>

        <div
          class="-mx-1 flex items-center gap-2 overflow-x-auto px-1 pb-1"
          role="group"
          aria-label="家庭成员快捷切换"
        >
          <button
            type="button"
            :aria-pressed="memberId === null"
            :disabled="membersLoading || !!membersError"
            :class="[
              'inline-flex shrink-0 cursor-pointer items-center gap-2 rounded-full border py-1.5 pl-1.5 pr-3 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55',
              memberId === null
                ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
            ]"
            @click="selectMember(null)"
          >
            <span
              :class="[
                'flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold',
                memberId === null
                  ? 'bg-white/15 text-white dark:bg-zinc-900/15 dark:text-zinc-950'
                  : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400',
              ]"
            >
              <Users class="h-3.5 w-3.5" aria-hidden="true" />
            </span>
            <span>全部成员</span>
          </button>

          <button
            v-for="m in members"
            :key="m.id"
            type="button"
            :aria-pressed="memberId === m.id"
            :disabled="membersLoading || !!membersError"
            :title="memberTooltip(m)"
            :class="[
              'inline-flex shrink-0 cursor-pointer items-center gap-2 rounded-full border py-1.5 pl-1.5 pr-3 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-55',
              memberId === m.id
                ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
            ]"
            @click="selectMember(m.id)"
          >
            <span
              :class="[
                'flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold',
                memberId === m.id
                  ? 'bg-white/20 text-white dark:bg-zinc-900/15 dark:text-zinc-950'
                  : 'bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-200',
              ]"
            >
              {{ (m.name || '?').slice(0, 1) }}
            </span>
            <span>{{ m.name }}</span>
            <span
              v-if="ageGroupLabel(m.age_group)"
              :class="[
                'text-[11px]',
                memberId === m.id
                  ? 'text-white/70 dark:text-zinc-950/65'
                  : 'text-zinc-400 dark:text-zinc-400',
              ]"
            >
              {{ ageGroupLabel(m.age_group) }}
            </span>
            <span
              v-if="m.allergies?.length || m.chronic_diseases?.length"
              class="inline-flex items-center gap-1"
              aria-hidden="true"
            >
              <span
                v-if="m.allergies?.length"
                class="h-1.5 w-1.5 rounded-full bg-rose-500"
              />
              <span
                v-if="m.chronic_diseases?.length"
                class="h-1.5 w-1.5 rounded-full bg-amber-500"
              />
            </span>
          </button>
        </div>

        <!-- Concise Selected Member Guard Context -->
        <div
          v-if="activeMember"
          class="flex flex-wrap items-center gap-1.5 rounded-lg border border-zinc-200/70 bg-zinc-50/70 px-3 py-2 text-xs dark:border-zinc-800/80 dark:bg-zinc-900/50"
        >
          <span class="font-medium text-zinc-700 dark:text-zinc-300">{{ activeMember.name }}档案防护：</span>
          <UiBadge
            v-for="allergy in activeMember.allergies"
            :key="`a-${allergy}`"
            variant="danger"
            size="sm"
          >
            过敏 · {{ allergy }}
          </UiBadge>
          <UiBadge
            v-for="disease in activeMember.chronic_diseases"
            :key="`d-${disease}`"
            variant="warning"
            size="sm"
          >
            慢病 · {{ disease }}
          </UiBadge>
          <span
            v-if="!activeMember.allergies?.length && !activeMember.chronic_diseases?.length"
            class="text-zinc-500 dark:text-zinc-400"
          >
            无已登记过敏或慢病禁忌，将仅按年龄与药品效期筛查
          </span>
        </div>
        <div
          v-else-if="!membersLoading && !membersError"
          class="flex items-center gap-1.5 text-xs text-zinc-500 dark:text-zinc-400"
        >
          <Info class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
          <span>当前为通用库存筛查；点击任意家庭成员可自动核对个人过敏与慢病禁忌。</span>
        </div>
      </div>

      <!-- 2. Clean Search Bar -->
      <div class="flex flex-col gap-2.5 sm:flex-row">
        <UiInput
          v-model="symptom"
          clearable
          class="h-10 flex-1"
          placeholder="输入症状或口语描述，如：发烧、拉肚子、嗓子痛、咳嗽"
          :disabled="membersLoading || !!membersError"
          @enter="search"
        >
          <template #prefix>
            <Search class="h-4 w-4" />
          </template>
        </UiInput>

        <UiButton
          variant="default"
          size="lg"
          class="w-full shrink-0 sm:w-auto sm:px-5"
          :loading="loading"
          :disabled="membersLoading || !!membersError"
          @click="search"
        >
          <Sparkles v-if="!loading" class="h-4 w-4" aria-hidden="true" />
          <span>智能匹配</span>
        </UiButton>
      </div>

      <!-- 3. Categorized Quick-Symptom Chip Groups (4 groups, 17 chips) -->
      <div class="grid grid-cols-1 gap-x-6 gap-y-2.5 border-t border-zinc-100 pt-4 md:grid-cols-2 dark:border-zinc-800/80">
        <div
          v-for="cat in SYMPTOM_CATEGORIES"
          :key="cat.name"
          class="flex flex-wrap items-center gap-2 sm:flex-nowrap"
        >
          <span class="w-16 shrink-0 text-xs font-medium text-zinc-400 dark:text-zinc-400">
            {{ cat.name }}
          </span>
          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="s in cat.items"
              :key="s"
              type="button"
              :disabled="membersLoading || !!membersError"
              :class="[
                'cursor-pointer rounded-full border px-2.5 py-1 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50',
                symptom.trim() === s
                  ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                  : 'border-zinc-200/90 bg-zinc-50/80 text-zinc-700 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50',
              ]"
              @click="quickSearch(s)"
            >
              {{ s }}
            </button>
          </div>
        </div>
      </div>
    </UiCard>

    <!-- Stale Member / Load Error Banner -->
    <div
      v-if="membersError"
      class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200/90 bg-rose-50/50 px-4 py-3 text-sm text-rose-900 dark:border-rose-900/60 dark:bg-rose-950/30 dark:text-rose-200"
      role="alert"
    >
      <div class="flex items-center gap-2.5">
        <AlertTriangle class="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" aria-hidden="true" />
        <span>{{ membersError }}</span>
      </div>
      <UiButton variant="outline" size="sm" @click="loadMembers">
        <RefreshCw class="h-3.5 w-3.5" aria-hidden="true" />
        <span>重新加载成员</span>
      </UiButton>
    </div>

    <!-- Search Error Banner -->
    <div
      v-if="searchError"
      class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200/90 bg-rose-50/50 px-4 py-3 text-sm text-rose-900 dark:border-rose-900/60 dark:bg-rose-950/30 dark:text-rose-200"
      role="alert"
    >
      <div class="flex items-center gap-2.5">
        <AlertTriangle class="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" aria-hidden="true" />
        <span>{{ searchError }}</span>
      </div>
      <UiButton variant="outline" size="sm" @click="search">
        <RefreshCw class="h-3.5 w-3.5" aria-hidden="true" />
        <span>重试查询</span>
      </UiButton>
    </div>

    <!-- Loading Skeleton -->
    <div v-if="loading" class="space-y-4" role="status" aria-live="polite">
      <div class="flex items-center gap-2 text-xs text-zinc-500 dark:text-zinc-400">
        <span class="live-dot" aria-hidden="true" />
        <span>正在结合药箱库存与成员档案智能匹配…</span>
      </div>
      <div class="grid grid-cols-1 gap-4 md:grid-cols-2">
        <UiCard v-for="i in 2" :key="i" padding="md" class="space-y-3">
          <div class="flex items-center justify-between">
            <UiSkeleton class="h-5 w-36" />
            <UiSkeleton class="h-5 w-20" rounded="full" />
          </div>
          <div class="flex gap-1.5">
            <UiSkeleton class="h-5 w-24" />
            <UiSkeleton class="h-5 w-20" />
          </div>
          <UiSkeleton class="h-4 w-3/4" />
          <UiSkeleton class="h-4 w-full" />
        </UiCard>
      </div>
    </div>

    <!-- Results Area -->
    <div v-if="result" class="space-y-5">
      <!-- Query Summary Strip -->
      <div
        class="flex flex-wrap items-center justify-between gap-2 px-0.5 text-xs"
        aria-live="polite"
      >
        <div class="flex flex-wrap items-center gap-2 text-zinc-600 dark:text-zinc-400">
          <UiBadge variant="outline" size="sm">本次筛查</UiBadge>
          <span class="font-semibold text-zinc-950 dark:text-zinc-50">{{ result.symptom }}</span>
          <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
          <span>{{ result.member_name || '全部成员（通用库存）' }}</span>
        </div>

        <div class="flex items-center gap-2">
          <UiBadge variant="safe" size="sm" dot class="num-tabular">
            安全可用 {{ result.recommended.length }}
          </UiBadge>
          <UiBadge
            v-if="result.filtered_out.length > 0"
            variant="danger"
            size="sm"
            dot
            class="num-tabular"
          >
            已拦截 {{ result.filtered_out.length }}
          </UiBadge>
        </div>
      </div>

      <!-- Matched Safe Recommendations Grid -->
      <section class="space-y-3" aria-label="安全可用药品推荐">
        <div class="flex flex-wrap items-center justify-between gap-2 px-0.5">
          <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
            安全可用推荐
            <span class="num-tabular ml-1 text-xs font-normal text-zinc-400 dark:text-zinc-400">
              ({{ result.recommended.length }})
            </span>
          </h2>
          <span
            v-if="result.recommended.length > 0"
            class="inline-flex items-center gap-1 text-xs text-emerald-700 dark:text-emerald-400"
          >
            <ShieldCheck class="h-3.5 w-3.5" aria-hidden="true" />
            <span>已通过效期与个体禁忌核验</span>
          </span>
        </div>

        <UiCard v-if="result.recommended.length === 0" padding="none">
          <UiEmptyState
            :icon="PackageSearch"
            title="药箱中暂无匹配的安全可用药品"
            description="可尝试切换其他常见症状关键词、调整用药成员，或查看下方已被系统自动拦截的禁忌或过期药品。"
          />
        </UiCard>

        <div v-else class="grid grid-cols-1 gap-4 md:grid-cols-2">
          <UiCard
            v-for="item in result.recommended"
            :key="item.id"
            padding="md"
            class="flex flex-col justify-between transition-colors hover:border-zinc-300 dark:hover:border-zinc-700"
          >
            <div>
              <!-- Card Title & Status Badges -->
              <div class="flex flex-wrap items-start justify-between gap-2">
                <div class="min-w-0">
                  <h3 class="text-base font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                    {{ item.medicine.name }}
                  </h3>
                  <p
                    v-if="item.medicine.generic_name && item.medicine.generic_name !== item.medicine.name"
                    class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400"
                  >
                    {{ item.medicine.generic_name }}
                  </p>
                </div>

                <div class="flex shrink-0 flex-wrap items-center gap-1.5">
                  <UiBadge variant="safe" size="sm" dot>
                    可安全选用
                  </UiBadge>
                  <UiBadge
                    v-if="item.status === 'EXPIRING'"
                    :variant="getExpiryMeta(item).badgeVariant"
                    size="sm"
                    class="num-tabular"
                  >
                    {{ getExpiryMeta(item).shortLabel || getExpiryMeta(item).label }}
                  </UiBadge>
                </div>
              </div>

              <!-- Monochrome Active Ingredients -->
              <div
                v-if="item.medicine.ingredients?.length"
                class="mt-3 flex flex-wrap gap-1.5"
              >
                <span
                  v-for="ing in item.medicine.ingredients"
                  :key="ing.id"
                  class="num-tabular rounded-md border border-zinc-200/70 bg-zinc-50 px-2 py-0.5 text-[11px] font-medium text-zinc-700 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300"
                >
                  {{ ing.name }} {{ ing.dose_per_unit_mg }}mg
                </span>
              </div>

              <!-- Usage, Stock & Location Details -->
              <div class="mt-3.5 space-y-1.5 text-xs text-zinc-600 dark:text-zinc-400">
                <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <span class="inline-flex items-center gap-1">
                    <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                    <span>{{ item.location }}</span>
                  </span>
                  <span class="num-tabular inline-flex items-center gap-1">
                    <Package class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                    <span>余 {{ item.quantity }}{{ item.unit }}</span>
                  </span>
                  <span class="num-tabular text-zinc-400 dark:text-zinc-400">
                    {{ formatDaysLeftText(item.days_left, item.status) }}
                  </span>
                </div>

                <div class="flex items-start gap-1.5 leading-relaxed">
                  <Clock class="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                  <span>{{ item.medicine.dosage_guide }}</span>
                </div>
              </div>
            </div>

            <!-- Deep-link Action Footer -->
            <div class="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 pt-3 dark:border-zinc-800/80">
              <span class="truncate text-[11px] text-zinc-400 dark:text-zinc-400">
                {{ item.medicine.specification || '按说明书遵医嘱服用' }}
              </span>
              <UiButton
                variant="outline"
                size="sm"
                class="w-full shrink-0 sm:w-auto"
                @click="goToConflictCheck(item)"
              >
                <span>去测多药冲突</span>
                <ArrowRight class="h-3.5 w-3.5" aria-hidden="true" />
              </UiButton>
            </div>
          </UiCard>
        </div>
      </section>

      <!-- Default-Expanded Auto-Intercepted Section -->
      <section
        v-if="result.filtered_out.length > 0"
        class="overflow-hidden rounded-xl border border-rose-200/90 bg-rose-50/40 dark:border-rose-900/60 dark:bg-rose-950/20"
        aria-label="系统自动拦截的不适用药品"
      >
        <button
          type="button"
          :aria-expanded="interceptExpanded"
          class="flex w-full cursor-pointer items-center justify-between gap-3 px-4 py-3.5 text-left transition-colors hover:bg-rose-50/80 dark:hover:bg-rose-950/35"
          @click="interceptExpanded = !interceptExpanded"
        >
          <div class="flex min-w-0 flex-wrap items-center gap-2">
            <ShieldAlert class="h-4 w-4 shrink-0 text-rose-600 dark:text-rose-400" aria-hidden="true" />
            <span class="text-sm font-semibold text-rose-950 dark:text-rose-100">
              系统已自动拦截 {{ result.filtered_out.length }} 盒不适用药品
            </span>
            <UiBadge variant="danger" size="sm" class="num-tabular">
              {{ result.filtered_out.length }} 盒
            </UiBadge>
          </div>

          <ChevronDown
            :class="[
              'h-4 w-4 shrink-0 text-rose-600/80 transition-transform duration-200 dark:text-rose-400/80',
              interceptExpanded && 'rotate-180',
            ]"
            aria-hidden="true"
          />
        </button>

        <div
          v-show="interceptExpanded"
          class="divide-y divide-rose-200/70 border-t border-rose-200/70 dark:divide-rose-900/50 dark:border-rose-900/50"
        >
          <div
            v-for="item in result.filtered_out"
            :key="item.inventory_item.id"
            class="bg-white/80 px-4 py-3.5 dark:bg-[#111113]/80"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  data-touch-exempt
                  class="cursor-pointer text-left text-sm font-semibold text-zinc-900 underline-offset-2 hover:underline dark:text-zinc-100"
                  @click="goToInventoryItem(item.inventory_item.id)"
                >
                  {{ item.inventory_item.medicine.name }}
                </button>
                <span class="text-xs text-zinc-400 dark:text-zinc-400">
                  {{ item.inventory_item.location }}
                </span>
              </div>

              <div class="flex items-center gap-2">
                <UiBadge
                  v-if="item.inventory_item.status === 'EXPIRED'"
                  :variant="getExpiryMeta(item.inventory_item).badgeVariant"
                  size="sm"
                  dot
                  class="num-tabular"
                >
                  {{ getExpiryMeta(item.inventory_item).label }}
                </UiBadge>
                <UiBadge v-else variant="danger" size="sm" dot>
                  个体禁忌拦截
                </UiBadge>
                <button
                  type="button"
                  data-touch-exempt
                  class="cursor-pointer text-xs font-medium text-rose-700 hover:underline dark:text-rose-300"
                  @click="goToInventoryItem(item.inventory_item.id)"
                >
                  去药箱处理 →
                </button>
              </div>
            </div>

            <div
              v-if="item.inventory_item.medicine.ingredients?.length"
              class="mt-2 flex flex-wrap gap-1.5"
            >
              <span
                v-for="ing in item.inventory_item.medicine.ingredients"
                :key="ing.id"
                class="rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] text-zinc-600 dark:bg-zinc-800/90 dark:text-zinc-400"
              >
                {{ ing.name }}
              </span>
            </div>

            <p class="mt-2.5 rounded-lg border border-rose-200/80 bg-rose-50/70 px-3 py-2 text-xs leading-relaxed text-rose-900 break-words dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-200">
              <strong class="font-semibold">拦截原因：</strong>{{ item.reason }}
            </p>
          </div>
        </div>
      </section>

      <!-- Quiet Clinical Disclaimer Footer -->
      <footer class="flex items-start gap-2 px-0.5 pt-1 text-xs leading-relaxed text-zinc-400 dark:text-zinc-400">
        <Info class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
        <span>本结果由四阶确定性规则引擎基于说明书与家庭档案生成，仅供参考，重症请及时就医。</span>
      </footer>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  Clock,
  Info,
  MapPin,
  Package,
  PackageSearch,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
} from 'lucide-vue-next'
import { extractApiError, membersApi, safetyApi } from '@/api'
import { formatDaysLeftText, getExpiryMeta } from '@/lib/expiry'
import { usePreferences } from '@/composables/usePreferences'
import {
  UiBadge,
  UiButton,
  UiCard,
  UiEmptyState,
  UiInput,
  UiSkeleton,
} from '@/components/ui'

const route = useRoute()
const router = useRouter()
const { preferences } = usePreferences()

const SYMPTOM_CATEGORIES = [
  { name: '感冒发烧', items: ['发烧', '感冒', '鼻塞', '流鼻涕'] },
  { name: '咽喉止咳', items: ['咳嗽', '嗓子痛', '咽痛', '咳痰'] },
  { name: '肠胃消化', items: ['腹泻', '拉肚子', '胃痛', '反酸', '消化不良'] },
  { name: '止痛过敏', items: ['头痛', '牙痛', '过敏', '皮肤瘙痒'] },
]

const members = ref([])
const memberId = ref(null)
const symptom = ref('发烧')
const loading = ref(false)
const membersLoading = ref(false)
const membersError = ref('')
const searchError = ref('')
const result = ref(null)
const interceptExpanded = ref(true)
let searchVersion = 0

const activeMember = computed(() =>
  members.value.find((m) => m.id === memberId.value) || null,
)

function ageGroupLabel(group) {
  return (
    {
      adult: '成人',
      child: '儿童',
      elder: '老人',
      pregnant: '孕期',
    }[group] || ''
  )
}

function memberTooltip(m) {
  const parts = [m.name]
  if (m.allergies?.length) parts.push(`过敏：${m.allergies.join('、')}`)
  if (m.chronic_diseases?.length) parts.push(`慢病：${m.chronic_diseases.join('、')}`)
  return parts.join(' ｜ ')
}

function resetSearch() {
  searchVersion++
  loading.value = false
  searchError.value = ''
  result.value = null
}

// Immediately invalidate any in-flight response when search criteria change.
watch([symptom, memberId], resetSearch, { flush: 'sync' })

async function search() {
  if (membersLoading.value || membersError.value) return
  const keyword = symptom.value.trim()
  if (!keyword) {
    toast.warning('请输入症状关键词')
    return
  }
  const version = ++searchVersion
  const selectedMember = memberId.value
  result.value = null
  searchError.value = ''
  loading.value = true
  try {
    const response = await safetyApi.recommendBySymptom(keyword, selectedMember)
    if (version !== searchVersion) return
    result.value = response
    interceptExpanded.value = true
  } catch (error) {
    if (version !== searchVersion) return
    if (error?.response?.status === 404) {
      membersError.value = '所选成员档案已变更，请重新加载成员后再查询'
    } else {
      searchError.value = extractApiError(error, '库存查询失败，请检查连接后重试')
    }
  } finally {
    if (version === searchVersion) loading.value = false
  }
}

function selectMember(id) {
  if (membersLoading.value || membersError.value) return
  if (memberId.value === id && result.value && !searchError.value) return
  memberId.value = id
  if (symptom.value.trim()) {
    search()
  }
}

function quickSearch(s) {
  symptom.value = s
  search()
}

function goToInventoryItem(itemId) {
  if (!itemId) return
  router.push({ path: '/inventory', query: { highlight: String(itemId) } })
}

function goToConflictCheck(item) {
  const query = { item_id: String(item.id) }
  if (memberId.value !== null && memberId.value !== undefined) {
    query.member_id = String(memberId.value)
  }
  router.push({ path: '/conflict', query })
}

function applyMemberQuery() {
  const raw = route.query.member_id
  if (raw === undefined || raw === null || String(raw).trim() === '') return false
  const parsed = Number(raw)
  if (!Number.isInteger(parsed) || parsed <= 0) return false
  if (members.value.some((m) => m.id === parsed)) {
    memberId.value = parsed
    return true
  }
  return false
}

watch(
  () => route.query.member_id,
  () => {
    if (!membersLoading.value && members.value.length && applyMemberQuery()) {
      if (symptom.value.trim()) search()
    }
  },
)

async function loadMembers() {
  if (membersLoading.value) return
  resetSearch()
  membersLoading.value = true
  membersError.value = ''
  try {
    members.value = await membersApi.list()
    if (!applyMemberQuery()) {
      const prefId = preferences.defaultMemberId
      if (prefId !== null && members.value.some((member) => member.id === prefId)) {
        memberId.value = prefId
      } else if (!members.value.some((member) => member.id === memberId.value)) {
        memberId.value = members.value[0]?.id ?? null
      }
    }
  } catch (err) {
    membersError.value = extractApiError(err, '成员档案加载失败，请重新加载后再查询')
    return
  } finally {
    membersLoading.value = false
  }
  await search()
}

onMounted(loadMembers)
</script>
