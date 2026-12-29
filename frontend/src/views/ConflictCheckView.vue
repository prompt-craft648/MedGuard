<template>
  <div class="space-y-5">
    <!-- Minimal Top Control Strip: Demo Presets + DDI Knowledge Base Trigger -->
    <UiCard padding="none" class="px-4 py-3">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <div class="flex min-w-0 flex-1 flex-wrap items-center gap-2">
          <span class="shrink-0 text-xs font-medium text-zinc-500 dark:text-zinc-400">
            一键演示场景
          </span>
          <span class="hidden h-3.5 w-px bg-zinc-200 sm:inline-block dark:bg-zinc-800" aria-hidden="true" />
          <div class="flex flex-wrap items-center gap-1.5">
            <button
              v-for="preset in DEMO_PRESETS"
              :key="preset.id"
              type="button"
              :disabled="checking || initialLoading"
              :class="[
                'inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50',
                activeDemoId === preset.id
                  ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                  : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50',
              ]"
              @click="applyDemo(preset)"
            >
              <span
                :class="[
                  'h-1.5 w-1.5 shrink-0 rounded-full',
                  activeDemoId === preset.id ? preset.activeDotClass : preset.dotClass,
                ]"
                aria-hidden="true"
              />
              <span>{{ preset.label }}</span>
            </button>
          </div>
        </div>

        <UiButton
          variant="outline"
          size="sm"
          class="w-full shrink-0 sm:w-auto"
          @click="openDdiDrawer"
        >
          <BookOpen class="h-3.5 w-3.5 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
          <span>配伍禁忌库</span>
          <span class="num-tabular text-zinc-500 dark:text-zinc-400">({{ ddiRulesCount }})</span>
        </UiButton>
      </div>
    </UiCard>

    <!-- Main Split Workspace -->
    <div class="grid grid-cols-1 items-start gap-5 lg:grid-cols-12">
      <!-- Left Column: Member & Medicine Selection -->
      <UiCard padding="md" class="lg:col-span-5">
        <template #header>
          <div class="flex items-center justify-between gap-2">
            <div class="min-w-0">
              <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                选择用药人与药箱药品
              </h2>
            </div>
            <div class="flex shrink-0 items-center gap-1.5">
              <UiBadge variant="neutral" size="sm" class="num-tabular">
                已选 {{ selectedItemIds.length }} 种
              </UiBadge>
              <UiButton
                variant="ghost"
                size="sm"
                :disabled="selectedItemIds.length === 0"
                class="px-2.5 text-xs text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100"
                @click="clearSelectedItems"
              >
                清空
              </UiButton>
            </div>
          </div>
        </template>

        <div class="space-y-4">
          <!-- Pre-selection Deep-Link Notice -->
          <div
            v-if="preselectNotice"
            class="flex items-start justify-between gap-2.5 rounded-lg border border-emerald-200/80 bg-emerald-50/60 px-3 py-2.5 text-xs text-emerald-900 dark:border-emerald-900/60 dark:bg-emerald-950/30 dark:text-emerald-200"
          >
            <div class="flex items-start gap-2 leading-relaxed">
              <CheckCircle2 class="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
              <span>{{ preselectNotice }}</span>
            </div>
            <button
              type="button"
              aria-label="关闭提示"
              class="inline-flex h-6 w-6 shrink-0 cursor-pointer items-center justify-center rounded text-emerald-700/70 transition-colors hover:bg-emerald-100 hover:text-emerald-950 dark:text-emerald-300/70 dark:hover:bg-emerald-900/50 dark:hover:text-emerald-100"
              @click="preselectNotice = ''"
            >
              <X class="h-3.5 w-3.5" />
            </button>
          </div>

          <!-- Initial Load Error -->
          <div
            v-if="initError"
            class="flex items-center justify-between gap-3 rounded-lg border border-rose-200/90 bg-rose-50/50 px-3.5 py-2.5 text-xs text-rose-800 dark:border-rose-900/60 dark:bg-rose-950/30 dark:text-rose-200"
          >
            <span>{{ initError }}</span>
            <UiButton variant="outline" size="sm" @click="loadData">重试</UiButton>
          </div>

          <!-- Step 1: Member Selector Strip -->
          <div class="space-y-2">
            <div class="flex items-center justify-between text-xs">
              <span class="font-medium text-zinc-700 dark:text-zinc-300">当前用药成员</span>
              <span class="text-zinc-400 dark:text-zinc-400">用于个体过敏与慢病禁忌核验</span>
            </div>

            <div v-if="initialLoading" class="flex flex-wrap gap-2">
              <UiSkeleton v-for="i in 4" :key="i" class="h-9 w-24" rounded="lg" />
            </div>

            <div v-else class="flex flex-wrap gap-1.5" role="radiogroup" aria-label="选择用药成员">
              <button
                type="button"
                role="radio"
                :aria-checked="selectedMemberId === null"
                :class="[
                  'inline-flex cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors',
                  selectedMemberId === null
                    ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                    : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
                ]"
                @click="selectMember(null)"
              >
                <span
                  :class="[
                    'flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] font-semibold',
                    selectedMemberId === null
                      ? 'bg-white/15 text-white dark:bg-zinc-900/15 dark:text-zinc-950'
                      : 'bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400',
                  ]"
                >
                  <User class="h-3 w-3" aria-hidden="true" />
                </span>
                <span>不限成员</span>
              </button>

              <button
                v-for="m in members"
                :key="m.id"
                type="button"
                role="radio"
                :aria-checked="selectedMemberId === m.id"
                :title="memberTooltip(m)"
                :class="[
                  'inline-flex cursor-pointer items-center gap-2 rounded-lg border px-2.5 py-1.5 text-xs font-medium transition-colors',
                  selectedMemberId === m.id
                    ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                    : 'border-zinc-200/90 bg-white text-zinc-700 hover:border-zinc-300 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-zinc-900/60 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
                ]"
                @click="selectMember(m.id)"
              >
                <span
                  :class="[
                    'flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[11px] font-semibold',
                    selectedMemberId === m.id
                      ? 'bg-white/20 text-white dark:bg-zinc-900/15 dark:text-zinc-950'
                      : 'bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-200',
                  ]"
                >
                  {{ (m.name || '?').slice(0, 1) }}
                </span>
                <span>{{ m.name }}</span>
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

            <!-- Selected Member Guard Summary -->
            <div
              v-if="activeMember"
              class="flex flex-wrap items-center gap-1.5 rounded-lg border border-zinc-200/70 bg-zinc-50/70 px-3 py-2 text-xs dark:border-zinc-800/80 dark:bg-zinc-900/50"
            >
              <UiBadge variant="outline" size="sm">{{ ageGroupLabel(activeMember.age_group) }}</UiBadge>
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
                档案无已登记过敏或慢病禁忌
              </span>
            </div>
          </div>

          <!-- Step 2: Searchable Medicine Checklist -->
          <div class="space-y-2.5">
            <div class="flex items-center justify-between text-xs">
              <span class="font-medium text-zinc-700 dark:text-zinc-300">勾选拟同时服用的药箱药品</span>
              <span class="num-tabular text-zinc-400 dark:text-zinc-400">
                共 {{ filteredInventory.length }} / {{ inventory.length }} 盒
              </span>
            </div>

            <UiInput
              v-model="medSearch"
              clearable
              placeholder="搜索药名、通用名、位置或有效成分..."
            >
              <template #prefix>
                <Search class="h-3.5 w-3.5" />
              </template>
            </UiInput>

            <div v-if="initialLoading" class="space-y-2">
              <UiSkeleton v-for="i in 5" :key="i" class="h-14 w-full" rounded="lg" />
            </div>

            <div
              v-else-if="filteredInventory.length === 0"
              class="rounded-lg border border-dashed border-zinc-200 bg-zinc-50/60 px-4 py-8 text-center dark:border-zinc-800 dark:bg-zinc-900/30"
            >
              <p class="text-xs text-zinc-500 dark:text-zinc-400">
                未在药箱中找到匹配「{{ medSearch }}」的药品或有效成分
              </p>
              <UiButton
                v-if="medSearch"
                variant="ghost"
                size="sm"
                class="mt-2"
                @click="medSearch = ''"
              >
                清除筛选
              </UiButton>
            </div>

            <div
              v-else
              class="max-h-[380px] space-y-1.5 overflow-y-auto pr-0.5"
              role="group"
              aria-label="药箱药品勾选列表"
            >
              <button
                v-for="item in filteredInventory"
                :key="item.id"
                type="button"
                role="checkbox"
                :aria-checked="isItemSelected(item.id)"
                :class="[
                  'flex w-full cursor-pointer items-start gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors',
                  isItemSelected(item.id)
                    ? 'border-zinc-900/80 bg-zinc-50/90 dark:border-zinc-300/80 dark:bg-zinc-900'
                    : 'border-zinc-200/80 bg-white hover:border-zinc-300 hover:bg-zinc-50/60 dark:border-zinc-800/90 dark:bg-[#111113] dark:hover:border-zinc-700 dark:hover:bg-zinc-900/60',
                ]"
                @click="toggleItem(item.id)"
              >
                <span
                  :class="[
                    'mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center rounded-[4px] border transition-colors',
                    isItemSelected(item.id)
                      ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950'
                      : 'border-zinc-300 bg-white dark:border-zinc-700 dark:bg-zinc-950',
                  ]"
                  aria-hidden="true"
                >
                  <Check v-if="isItemSelected(item.id)" class="h-3 w-3 stroke-[2.5]" />
                </span>

                <div class="min-w-0 flex-1">
                  <div class="flex flex-wrap items-center justify-between gap-1.5">
                    <span class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                      {{ item.medicine.name }}
                    </span>
                    <div class="flex flex-wrap items-center gap-1">
                      <UiBadge
                        v-if="!isItemSelected(item.id) && relatedBoxConflictMap.has(item.id)"
                        :variant="relatedBoxConflictMap.get(item.id).maxSeverity === 'HIGH' ? 'danger' : 'warning'"
                        size="sm"
                        dot
                        :title="relatedBoxConflictMap.get(item.id).reasons.map((r) => r.title).join('；')"
                      >
                        {{ relatedBoxConflictMap.get(item.id).maxSeverity === 'HIGH' ? '与已选高危冲突' : '与已选冲突' }}
                      </UiBadge>
                      <UiBadge
                        v-if="item.status !== 'NORMAL'"
                        :variant="getExpiryMeta(item).badgeVariant"
                        size="sm"
                        :dot="item.status !== 'USED_UP'"
                        class="num-tabular"
                      >
                        {{ getExpiryMeta(item).shortLabel || getExpiryMeta(item).label }}
                      </UiBadge>
                    </div>
                  </div>

                  <div
                    v-if="item.medicine.ingredients?.length"
                    class="mt-1.5 flex flex-wrap items-center gap-1"
                  >
                    <span
                      v-for="ing in item.medicine.ingredients.slice(0, 3)"
                      :key="ing.id"
                      class="rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] leading-tight text-zinc-600 dark:bg-zinc-800/90 dark:text-zinc-400"
                    >
                      {{ ing.name }}
                    </span>
                    <span
                      v-if="item.medicine.ingredients.length > 3"
                      :title="item.medicine.ingredients.map((i) => i.name).join('、')"
                      class="num-tabular rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium leading-tight text-zinc-500 dark:bg-zinc-800/90 dark:text-zinc-400"
                    >
                      +{{ item.medicine.ingredients.length - 3 }}
                    </span>
                  </div>
                </div>
              </button>
            </div>
          </div>

          <!-- Primary Obsidian CTA -->
          <UiButton
            variant="default"
            size="lg"
            class="w-full"
            :loading="checking"
            :disabled="initialLoading"
            @click="runCheck"
          >
            <ShieldCheck v-if="!checking" class="h-4 w-4" aria-hidden="true" />
            <span>{{ checking ? '四阶规则引擎校验中...' : '开始四阶安全检测' }}</span>
          </UiButton>
        </div>
      </UiCard>

      <!-- Right Column: 4-Stage Rule Engine Safety Report -->
      <div ref="reportCardRef" class="lg:col-span-7">
      <UiCard padding="md">
        <template #header>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2">
              <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                检测报告
              </h2>
              <span class="text-xs text-zinc-400 dark:text-zinc-400">
                四阶确定性规则引擎
              </span>
            </div>

            <UiButton
              v-if="result"
              variant="outline"
              size="sm"
              @click="copySafetyReport"
            >
              <Check v-if="copied" class="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
              <Copy v-else class="h-3.5 w-3.5 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
              <span>{{ copied ? '已复制报告' : '复制安全报告' }}</span>
            </UiButton>
          </div>
        </template>

        <div class="space-y-5">
          <!-- Sleek 4-Stage Clinical Stepper (Direct on Card Surface, No Nested Grey Boxes) -->
          <div
            :key="`stepper-${reportRunId}`"
            class="grid grid-cols-2 gap-2 sm:grid-cols-4"
            aria-label="四阶规则引擎校验阶段"
          >
            <div
              v-for="stage in pipelineStages"
              :key="stage.key"
              :class="[
                'rounded-lg border px-3 py-2.5 transition-colors duration-150',
                stageCardClass(stage.state),
              ]"
            >
              <div class="flex items-center justify-between gap-1.5">
                <span class="num-tabular text-[11px] font-semibold tracking-wide text-zinc-400 dark:text-zinc-400">
                  {{ stage.code }}
                </span>
                <span
                  :class="[
                    'inline-flex items-center gap-1 text-[11px] font-medium whitespace-nowrap',
                    stageStatusTextClass(stage.state),
                  ]"
                >
                  <XCircle v-if="stage.state === 'danger'" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <AlertTriangle v-else-if="stage.state === 'warning'" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <CheckCircle2 v-else-if="stage.state === 'safe'" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  <span
                    v-else
                    :class="[
                      'h-1.5 w-1.5 rounded-full',
                      stage.state === 'scanning' ? 'animate-pulse bg-zinc-900 dark:bg-zinc-100' : 'bg-zinc-300 dark:bg-zinc-600',
                    ]"
                    aria-hidden="true"
                  />
                  <span class="num-tabular">{{ stage.statusText }}</span>
                </span>
              </div>
              <div class="mt-1 text-xs font-medium text-zinc-900 dark:text-zinc-100">
                {{ stage.label }}
              </div>
            </div>
          </div>

          <!-- Empty State before First Check -->
          <UiEmptyState
            v-if="!result && !checking"
            :icon="ShieldCheck"
            title="等待执行四阶安全检测"
            description="在左侧选择用药成员并勾选拟同服药品，或点击顶部一键演示场景快速检验规则引擎。"
          />

          <!-- Checking Loading Skeleton -->
          <div v-else-if="checking" class="space-y-4" role="status" aria-label="正在执行四阶安全检测">
            <UiSkeleton class="h-24 w-full" rounded="xl" />
            <div class="space-y-2.5">
              <UiSkeleton class="h-4 w-44" />
              <UiSkeleton class="h-14 w-full" rounded="lg" />
              <UiSkeleton class="h-14 w-full" rounded="lg" />
            </div>
            <UiSkeleton class="h-28 w-full" rounded="xl" />
          </div>

          <!-- Report Content -->
          <div v-else class="space-y-5">
            <!-- Structured Verdict Callout (Calm High-Contrast Clinical Card) -->
            <div
              :class="[
                'rounded-xl border p-4 sm:p-5',
                verdictCardClass(result.overall_level),
              ]"
            >
              <div class="flex items-start gap-3.5">
                <div
                  :class="[
                    'mt-0.5 flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border',
                    verdictIconBoxClass(result.overall_level),
                  ]"
                >
                  <ShieldAlert v-if="result.overall_level === 'HIGH'" class="h-5 w-5" aria-hidden="true" />
                  <AlertTriangle v-else-if="result.overall_level === 'MEDIUM'" class="h-5 w-5" aria-hidden="true" />
                  <ShieldCheck v-else class="h-5 w-5" aria-hidden="true" />
                </div>

                <div class="min-w-0 flex-1 space-y-1.5">
                  <div class="flex flex-wrap items-center gap-2">
                    <h3
                      :class="[
                        'text-base font-semibold tracking-tight',
                        verdictTitleClass(result.overall_level),
                      ]"
                    >
                      {{ verdictHeadline(result.overall_level) }}
                    </h3>
                    <UiBadge
                      v-if="result.warnings?.length"
                      :variant="result.overall_level === 'HIGH' ? 'danger' : 'warning'"
                      size="sm"
                      dot
                      class="num-tabular"
                    >
                      {{ result.warnings.length }} 项风险
                    </UiBadge>
                  </div>

                  <div class="flex flex-col gap-1 text-xs leading-relaxed text-zinc-600 sm:block dark:text-zinc-300">
                    <span>
                      用药成员：<strong class="font-medium text-zinc-900 dark:text-zinc-100">{{ result.member_name || '未指定成员' }}</strong>
                    </span>
                    <span class="mx-2 hidden text-zinc-300 sm:inline dark:text-zinc-700" aria-hidden="true">·</span>
                    <span class="break-words">
                      检测药品：<strong class="font-medium text-zinc-900 dark:text-zinc-100">{{ (result.checked_medicines || []).join(' + ') }}</strong>
                    </span>
                  </div>

                  <p
                    v-if="selectedItemIds.length === 1 && result.overall_level === 'SAFE' && relatedBoxConflicts.length > 0"
                    class="pt-1 text-xs font-medium leading-relaxed text-amber-800 dark:text-amber-300"
                  >
                    单药本身未触发效期或个体禁忌，但已自动排查出您药箱内有 {{ relatedBoxConflicts.length }} 种药品与它存在同服冲突，详见下方清单。
                  </p>
                </div>
              </div>
            </div>

            <!-- Member-Skipped Clinical Notice (Layer 3 Transparency) -->
            <div
              v-if="isMemberLayerSkipped"
              role="note"
              class="flex items-start gap-2 rounded-lg border border-zinc-200/90 bg-zinc-50/90 px-3.5 py-2.5 text-xs leading-relaxed text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300"
            >
              <Info class="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-500 dark:text-zinc-400" aria-hidden="true" />
              <span>未指定家庭成员，已跳过第 3 层个体过敏与慢病禁忌校验</span>
            </div>

            <!-- Prominent Box-Wide Conflicting Drugs Panel (Single-Medicine Check Priority) -->
            <div
              v-if="selectedItemIds.length === 1 && relatedBoxConflicts.length > 0"
              class="space-y-2.5"
              aria-label="药箱内同服冲突药品清单"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="flex items-center gap-2">
                  <h3 class="text-xs font-semibold tracking-wide text-zinc-900 dark:text-zinc-100">
                    药箱内与该药存在同服冲突的药品
                  </h3>
                  <UiBadge
                    :variant="relatedBoxConflicts.some((c) => c.maxSeverity === 'HIGH') ? 'danger' : 'warning'"
                    size="sm"
                    dot
                    class="num-tabular"
                  >
                    共 {{ relatedBoxConflicts.length }} 种
                  </UiBadge>
                </div>

                <UiButton
                  v-if="relatedBoxConflicts.length > 1"
                  variant="outline"
                  size="sm"
                  :disabled="checking"
                  @click="addAllConflictingAndRecheck"
                >
                  <Plus class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>全部加入联合检测</span>
                </UiButton>
              </div>

              <div class="space-y-2.5">
                <article
                  v-for="entry in relatedBoxConflicts"
                  :key="`box-conflict-${entry.item.id}`"
                  :class="[
                    'rounded-xl border p-3.5 transition-colors',
                    entry.maxSeverity === 'HIGH'
                      ? 'border-rose-200/90 bg-rose-50/40 dark:border-rose-900/60 dark:bg-rose-950/20'
                      : 'border-amber-200/90 bg-amber-50/40 dark:border-amber-900/60 dark:bg-amber-950/20',
                  ]"
                >
                  <div class="flex flex-wrap items-start justify-between gap-2.5">
                    <div class="min-w-0 flex-1 space-y-1.5">
                      <div class="flex flex-wrap items-center gap-1.5">
                        <span class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                          {{ entry.item.medicine.name }}
                        </span>
                        <UiBadge
                          :variant="entry.maxSeverity === 'HIGH' ? 'danger' : 'warning'"
                          size="sm"
                          dot
                        >
                          {{ entry.maxSeverity === 'HIGH' ? '高危同服冲突' : '中危配伍冲突' }}
                        </UiBadge>
                        <UiBadge
                          v-if="entry.item.status !== 'NORMAL'"
                          :variant="getExpiryMeta(entry.item).badgeVariant"
                          size="sm"
                        >
                          {{ getExpiryMeta(entry.item).shortLabel || getExpiryMeta(entry.item).label }}
                        </UiBadge>
                      </div>

                      <div
                        v-for="(reason, rIdx) in entry.reasons"
                        :key="rIdx"
                        class="space-y-0.5 text-xs leading-relaxed"
                      >
                        <div class="font-medium text-zinc-900 dark:text-zinc-100">
                          <span
                            :class="
                              reason.severity === 'HIGH'
                                ? 'text-rose-700 dark:text-rose-300'
                                : 'text-amber-700 dark:text-amber-300'
                            "
                          >
                            [{{ reason.layerLabel }}]
                          </span>
                          {{ reason.title }}
                        </div>
                        <div class="text-zinc-600 dark:text-zinc-300">
                          {{ reason.detail }}
                        </div>
                        <div v-if="reason.advice" class="text-[11px] text-zinc-500 dark:text-zinc-400">
                          建议：{{ reason.advice }}
                        </div>
                      </div>
                    </div>

                    <UiButton
                      variant="default"
                      size="sm"
                      class="shrink-0"
                      :disabled="checking"
                      @click="addConflictingItemAndRecheck(entry.item.id)"
                    >
                      <Plus class="h-3.5 w-3.5" aria-hidden="true" />
                      <span>加入联合检测</span>
                    </UiButton>
                  </div>
                </article>
              </div>
            </div>

            <!-- External DDI Reference when Single Drug Has No In-Box Conflicts -->
            <div
              v-else-if="selectedItemIds.length === 1 && externalDdiReminders.length > 0"
              class="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-3.5 py-3 text-xs leading-relaxed text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-300"
            >
              <div class="font-semibold text-zinc-900 dark:text-zinc-100">
                配伍禁忌参考（当前药箱内暂无其他冲突药品）
              </div>
              <p class="mt-1">
                若后续外购药品，请避免与含以下成分的药品同服：
                <span class="font-medium text-zinc-900 dark:text-zinc-100">
                  {{ externalDdiReminders.map((r) => `${r.otherIngredient}（${r.reaction_name}）`).join('；') }}
                </span>
              </p>
            </div>

            <!-- Tremor BarList-Style Daily Dose Ceiling Meters -->
            <div v-if="result.dose_summaries?.length" class="space-y-2.5">
              <div class="flex flex-wrap items-baseline justify-between gap-2">
                <h3 class="text-xs font-semibold tracking-wide text-zinc-900 dark:text-zinc-100">
                  有效成分日安全极量监测
                </h3>
                <span class="text-[11px] text-zinc-500 dark:text-zinc-400">
                  按说明书频次与对应人群日极量估算
                </span>
              </div>

              <div class="divide-y divide-zinc-100 rounded-xl border border-zinc-200/80 bg-white dark:divide-zinc-800/80 dark:border-zinc-800 dark:bg-[#111113]">
                <div
                  v-for="d in result.dose_summaries"
                  :key="d.ingredient_name"
                  class="space-y-2 px-4 py-3"
                >
                  <div class="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1">
                    <div class="flex flex-wrap items-center gap-1.5">
                      <span class="text-sm font-medium text-zinc-900 dark:text-zinc-100">
                        {{ d.ingredient_name }}
                      </span>
                      <UiBadge
                        v-if="isDuplicateDose(d)"
                        variant="danger"
                        size="sm"
                      >
                        叠加
                      </UiBadge>
                      <UiBadge
                        v-if="hasAdjustedDoseCap(d)"
                        variant="warning"
                        size="sm"
                        class="num-tabular"
                      >
                        人群日极量 {{ d.adjusted_max_daily_dose_mg }}mg
                      </UiBadge>
                    </div>

                    <div
                      class="num-tabular text-xs text-zinc-500 dark:text-zinc-400"
                      :title="doseCapTooltip(d)"
                    >
                      <span>单份 {{ d.total_unit_dose_mg }}mg</span>
                      <span class="mx-1 text-zinc-300 dark:text-zinc-700">·</span>
                      <span>按一日 {{ doseFrequencyPerDay(d) }} 次估算</span>
                      <span class="mx-1 text-zinc-300 dark:text-zinc-700">·</span>
                      <span>
                        占{{ hasAdjustedDoseCap(d) ? '人群' : '成人' }}极量
                        <strong :class="['font-semibold', doseRatioTextClass(d.daily_3x_ratio_pct)]">
                          {{ d.daily_3x_ratio_pct }}%
                        </strong>
                      </span>
                    </div>
                  </div>

                  <div
                    class="h-1.5 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800"
                    role="progressbar"
                    :aria-valuenow="Math.round(d.daily_3x_ratio_pct)"
                    aria-valuemin="0"
                    aria-valuemax="100"
                    :aria-label="`${d.ingredient_name} 按一日 ${doseFrequencyPerDay(d)} 次估算，占日安全极量 ${d.daily_3x_ratio_pct}%`"
                  >
                    <div
                      :class="['h-full rounded-full transition-all duration-300', doseBarFillClass(d.daily_3x_ratio_pct)]"
                      :style="{ width: `${Math.min(100, Math.max(0, Number(d.daily_3x_ratio_pct) || 0))}%` }"
                    />
                  </div>

                  <div
                    v-if="hasAdjustedDoseCap(d)"
                    class="num-tabular text-[11px] text-amber-700 dark:text-amber-300"
                  >
                    已按当前用药人群保守下调日极量至 {{ d.adjusted_max_daily_dose_mg }}mg（成人标准 {{ d.max_daily_dose_mg }}mg）
                  </div>

                  <div
                    v-if="isDuplicateDose(d) && d.involved_medicines?.length"
                    class="text-[11px] text-zinc-500 dark:text-zinc-400"
                  >
                    来源药品：{{ d.involved_medicines.join(' + ') }}
                  </div>
                </div>
              </div>
            </div>

            <!-- Grouped Findings List (Sorted HIGH-first) -->
            <div v-if="sortedWarnings.length > 0" class="space-y-2.5">
              <div class="flex items-center justify-between">
                <h3 class="text-xs font-semibold tracking-wide text-zinc-900 dark:text-zinc-100">
                  风险拦截明细
                </h3>
                <span class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-400">
                  共 {{ sortedWarnings.length }} 项（按风险从高到低）
                </span>
              </div>

              <div class="space-y-3">
                <article
                  v-for="(w, idx) in sortedWarnings"
                  :key="`${w.layer}-${idx}`"
                  :class="[
                    'rounded-xl border p-4 transition-colors',
                    w.severity === 'HIGH'
                      ? 'border-rose-200/90 bg-rose-50/35 dark:border-rose-900/60 dark:bg-rose-950/20'
                      : 'border-amber-200/90 bg-amber-50/35 dark:border-amber-900/60 dark:bg-amber-950/20',
                  ]"
                >
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <div class="flex flex-wrap items-center gap-1.5">
                      <UiBadge
                        :variant="w.severity === 'HIGH' ? 'danger' : 'warning'"
                        size="sm"
                        dot
                      >
                        {{ layerShortLabel(w.layer) }}
                      </UiBadge>
                      <span
                        :class="[
                          'text-xs font-medium',
                          w.severity === 'HIGH'
                            ? 'text-rose-700 dark:text-rose-300'
                            : 'text-amber-700 dark:text-amber-300',
                        ]"
                      >
                        {{ w.severity === 'HIGH' ? '高危拦截' : '中危提示' }}
                      </span>
                    </div>

                    <div
                      v-if="w.involved_medicines?.length"
                      class="flex flex-wrap items-center gap-1"
                    >
                      <span
                        v-for="med in w.involved_medicines"
                        :key="med"
                        class="rounded border border-zinc-200/80 bg-white/80 px-1.5 py-0.5 text-[11px] text-zinc-600 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300"
                      >
                        {{ med }}
                      </span>
                    </div>
                  </div>

                  <h4 class="mt-2.5 text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                    {{ w.title }}
                  </h4>

                  <p class="mt-1.5 text-xs leading-relaxed text-zinc-600 dark:text-zinc-300">
                    {{ w.detail }}
                  </p>

                  <div class="mt-3 flex items-start gap-2 rounded-lg border border-zinc-200/70 bg-white/85 px-3 py-2 text-xs leading-relaxed text-zinc-700 dark:border-zinc-800 dark:bg-[#111113]/85 dark:text-zinc-300">
                    <Stethoscope class="mt-0.5 h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                    <span>
                      <strong class="font-semibold text-zinc-900 dark:text-zinc-100">处置建议：</strong>
                      {{ w.advice }}
                    </span>
                  </div>
                </article>
              </div>
            </div>

            <!-- Remaining Box Conflicts for Multi-Drug Checks -->
            <div
              v-if="selectedItemIds.length > 1 && relatedBoxConflicts.length > 0"
              class="space-y-2 rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-3.5 dark:border-zinc-800 dark:bg-zinc-900/40"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <span class="text-xs font-semibold text-zinc-800 dark:text-zinc-200">
                  药箱内另有 {{ relatedBoxConflicts.length }} 种未勾选药品与当前组合存在冲突
                </span>
                <button
                  type="button"
                  data-touch-exempt
                  class="cursor-pointer text-xs font-medium text-zinc-600 underline-offset-2 hover:text-zinc-950 hover:underline dark:text-zinc-400 dark:hover:text-zinc-100"
                  @click="addAllConflictingAndRecheck"
                >
                  全部加入复检
                </button>
              </div>
              <div class="flex flex-wrap gap-1.5">
                <button
                  v-for="entry in relatedBoxConflicts"
                  :key="`extra-conflict-${entry.item.id}`"
                  type="button"
                  data-touch-exempt
                  :class="[
                    'inline-flex cursor-pointer items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium transition-colors',
                    entry.maxSeverity === 'HIGH'
                      ? 'border-rose-200/90 bg-white text-rose-700 hover:bg-rose-50 dark:border-rose-900/60 dark:bg-zinc-950 dark:text-rose-300 dark:hover:bg-rose-950/40'
                      : 'border-amber-200/90 bg-white text-amber-800 hover:bg-amber-50 dark:border-amber-900/60 dark:bg-zinc-950 dark:text-amber-300 dark:hover:bg-amber-950/40',
                  ]"
                  :title="entry.reasons.map((r) => `${r.title}（${r.detail}）`).join('；')"
                  @click="addConflictingItemAndRecheck(entry.item.id)"
                >
                  <Plus class="h-3 w-3 shrink-0" aria-hidden="true" />
                  <span>{{ entry.item.medicine.name }}</span>
                  <span class="text-[11px] opacity-80">· {{ entry.reasons[0]?.title }}</span>
                </button>
              </div>
            </div>

            <!-- Quiet Clinical Disclaimer -->
            <div class="flex items-start gap-2 border-t border-zinc-100 pt-3 text-xs leading-relaxed text-zinc-400 dark:border-zinc-800/80 dark:text-zinc-400">
              <Info class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>{{ result.disclaimer }}</span>
            </div>
          </div>
        </div>
      </UiCard>
      </div>
    </div>

    <!-- Recent Audit Logs Section -->
    <UiCard padding="none">
      <template #header>
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
              最近安全检测留痕
            </h2>
            <UiBadge v-if="logs.length > 0" variant="neutral" size="sm" class="num-tabular">
              {{ logs.length }} 条
            </UiBadge>
          </div>

          <div class="flex items-center gap-1">
            <UiButton
              variant="ghost"
              size="sm"
              :loading="logsLoading"
              @click="loadLogs"
            >
              <RefreshCw v-if="!logsLoading" class="h-3.5 w-3.5" aria-hidden="true" />
              <span>刷新</span>
            </UiButton>
            <UiButton
              variant="ghost"
              size="sm"
              :disabled="logs.length === 0 || clearingLogs"
              class="text-zinc-500 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-400 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
              @click="clearLogsDialogOpen = true"
            >
              <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
              <span>清空记录</span>
            </UiButton>
          </div>
        </div>
      </template>

      <UiEmptyState
        v-if="logs.length === 0"
        :icon="ClipboardList"
        compact
        title="暂无检测留痕记录"
        description="执行一次多药冲突检测后，系统将自动归档检测时间、用药人与拦截结论。"
      />

      <template v-else>
        <!-- Desktop Hairline Table -->
        <div class="hidden overflow-x-auto md:block">
          <table class="w-full border-collapse text-left text-sm">
            <thead>
              <tr class="border-b border-zinc-200/80 bg-zinc-50/70 text-xs font-medium text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900/40 dark:text-zinc-400">
                <th class="whitespace-nowrap px-5 py-2.5 font-medium">检测时间</th>
                <th class="whitespace-nowrap px-4 py-2.5 font-medium">用药成员</th>
                <th class="px-4 py-2.5 font-medium">涉及药品</th>
                <th class="whitespace-nowrap px-4 py-2.5 font-medium">风险等级</th>
                <th class="px-4 py-2.5 font-medium">结论摘要</th>
                <th class="whitespace-nowrap px-5 py-2.5 text-right font-medium">操作</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-zinc-100 dark:divide-zinc-800/80">
              <tr
                v-for="row in logs"
                :key="row.id"
                class="transition-colors hover:bg-zinc-50/70 dark:hover:bg-zinc-900/40"
              >
                <td class="num-tabular whitespace-nowrap px-5 py-3 text-xs text-zinc-500 dark:text-zinc-400">
                  {{ formatTime(row.created_at) }}
                </td>
                <td class="whitespace-nowrap px-4 py-3 text-xs font-medium text-zinc-900 dark:text-zinc-100">
                  {{ row.member_name }}
                </td>
                <td class="max-w-[260px] px-4 py-3 text-xs text-zinc-700 dark:text-zinc-300">
                  {{ (row.checked_medicines || []).join(' + ') }}
                </td>
                <td class="whitespace-nowrap px-4 py-3">
                  <UiBadge :variant="logLevelVariant(row.overall_level)" size="sm" dot>
                    {{ logLevelLabel(row.overall_level) }}
                  </UiBadge>
                </td>
                <td class="max-w-[300px] px-4 py-3 text-xs text-zinc-600 dark:text-zinc-400">
                  {{ row.summary }}
                </td>
                <td class="whitespace-nowrap px-5 py-3 text-right">
                  <UiButton
                    variant="ghost"
                    size="sm"
                    :disabled="deletingLogId === row.id"
                    class="px-2.5 text-xs text-zinc-500 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-400 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
                    @click="requestDeleteLog(row)"
                  >
                    删除
                  </UiButton>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Mobile Compact Cards -->
        <div class="divide-y divide-zinc-100 md:hidden dark:divide-zinc-800/80">
          <div v-for="row in logs" :key="row.id" class="space-y-1.5 px-4 py-3.5">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2">
                <UiBadge :variant="logLevelVariant(row.overall_level)" size="sm" dot>
                  {{ logLevelLabel(row.overall_level) }}
                </UiBadge>
                <span class="text-xs font-semibold text-zinc-900 dark:text-zinc-100">
                  {{ row.member_name }}
                </span>
              </div>

              <UiButton
                variant="ghost"
                size="sm"
                :disabled="deletingLogId === row.id"
                class="px-2.5 text-xs text-zinc-500 hover:text-rose-600 dark:text-zinc-400 dark:hover:text-rose-400"
                @click="requestDeleteLog(row)"
              >
                删除
              </UiButton>
            </div>

            <div class="text-xs font-medium text-zinc-800 dark:text-zinc-200">
              {{ (row.checked_medicines || []).join(' + ') }}
            </div>
            <div class="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
              {{ row.summary }}
            </div>
            <div class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-400">
              {{ formatTime(row.created_at) }}
            </div>
          </div>
        </div>
      </template>
    </UiCard>

    <!-- DDI Knowledge Base Slide-Over Sheet -->
    <UiSheet
      v-model:open="ddiDrawerVisible"
      side="right"
      width="520px"
      title="配伍禁忌知识库（DDI）"
      :description="`内置 ${ddiRulesCount} 条高可信药物相互作用确定性规则，零幻觉即时拦截`"
    >
      <div class="space-y-4">
        <!-- Search & Severity Segmented Control -->
        <div class="space-y-2.5">
          <UiInput
            v-model="ddiSearch"
            clearable
            placeholder="搜索有效成分、禁忌机制或处置建议（如：乙醇、头孢）"
          >
            <template #prefix>
              <Search class="h-3.5 w-3.5" />
            </template>
          </UiInput>

          <div
            class="grid grid-cols-3 gap-1 rounded-lg bg-zinc-100 p-1 dark:bg-zinc-900"
            role="tablist"
            aria-label="按风险等级筛选配伍禁忌"
          >
            <button
              v-for="tab in ddiFilterTabs"
              :key="tab.value"
              type="button"
              role="tab"
              :aria-selected="ddiSeverityFilter === tab.value"
              :class="[
                'cursor-pointer rounded-md px-2.5 py-1.5 text-xs font-medium transition-all',
                ddiSeverityFilter === tab.value
                  ? 'bg-white text-zinc-950 shadow-xs dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-500 hover:text-zinc-800 dark:text-zinc-400 dark:hover:text-zinc-200',
              ]"
              @click="ddiSeverityFilter = tab.value"
            >
              <span>{{ tab.label }}</span>
              <span class="num-tabular ml-1 text-[11px] opacity-70">{{ tab.count }}</span>
            </button>
          </div>
        </div>

        <!-- Error State with Retry -->
        <div
          v-if="ddiError"
          class="flex items-center justify-between gap-3 rounded-xl border border-amber-200/90 bg-amber-50/60 px-3.5 py-3 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/30 dark:text-amber-200"
        >
          <span>{{ ddiError }}</span>
          <UiButton variant="outline" size="sm" @click="loadDdiRules(true)">
            重试
          </UiButton>
        </div>

        <!-- Loading Skeleton -->
        <div v-if="ddiLoading" class="space-y-3">
          <UiSkeleton v-for="i in 5" :key="i" class="h-28 w-full" rounded="xl" />
        </div>

        <!-- Empty Filtered Result -->
        <UiEmptyState
          v-else-if="filteredDdiRules.length === 0"
          :icon="BookOpen"
          compact
          title="未检索到匹配的配伍禁忌规则"
          description="尝试清空关键词或切换风险等级筛选。"
        />

        <!-- Structured DDI Pair Cards -->
        <div v-else class="space-y-2.5">
          <article
            v-for="rule in filteredDdiRules"
            :key="rule.id"
            class="rounded-xl border border-zinc-200/80 bg-white p-3.5 transition-colors hover:border-zinc-300 dark:border-zinc-800 dark:bg-[#111113] dark:hover:border-zinc-700"
          >
            <div class="flex flex-wrap items-center justify-between gap-2">
              <div class="flex flex-wrap items-center gap-1.5">
                <span class="rounded-md bg-zinc-100 px-2 py-0.5 text-xs font-semibold text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100">
                  {{ rule.ingredient_a }}
                </span>
                <ArrowLeftRight class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-400" aria-hidden="true" />
                <span class="rounded-md bg-zinc-100 px-2 py-0.5 text-xs font-semibold text-zinc-900 dark:bg-zinc-800 dark:text-zinc-100">
                  {{ rule.ingredient_b }}
                </span>
              </div>

              <UiBadge
                :variant="rule.severity === 'HIGH' ? 'danger' : 'warning'"
                size="sm"
                dot
              >
                {{ rule.severity === 'HIGH' ? '高危' : '中危' }}
              </UiBadge>
            </div>

            <div class="mt-2.5 text-sm font-semibold text-zinc-950 dark:text-zinc-50">
              {{ rule.reaction_name }}
            </div>

            <p class="mt-1.5 text-xs leading-relaxed text-zinc-600 dark:text-zinc-400">
              <strong class="font-medium text-zinc-800 dark:text-zinc-200">临床建议：</strong>
              {{ rule.advice }}
            </p>
          </article>
        </div>
      </div>
    </UiSheet>

    <!-- Single Log Delete Confirmation -->
    <UiConfirmDialog
      :open="pendingDeleteLog !== null"
      title="删除检测留痕"
      :description="
        pendingDeleteLog
          ? `确认删除「${pendingDeleteLog.member_name}」在 ${formatTime(pendingDeleteLog.created_at)} 的检测记录？删除后不可恢复。`
          : ''
      "
      confirm-text="确认删除"
      destructive
      :loading="deletingLogId !== null"
      @update:open="(val) => { if (!val) pendingDeleteLog = null }"
      @confirm="confirmDeleteLog"
    />

    <!-- Clear All Logs Confirmation -->
    <UiConfirmDialog
      v-model:open="clearLogsDialogOpen"
      title="清空所有检测留痕"
      :description="`确认清空全部 ${logs.length} 条安全检测留痕记录？清空后不可恢复。`"
      confirm-text="确认清空"
      destructive
      :loading="clearingLogs"
      @confirm="confirmClearLogs"
    />
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  AlertTriangle,
  ArrowLeftRight,
  BookOpen,
  Check,
  CheckCircle2,
  ClipboardList,
  Copy,
  Info,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Stethoscope,
  Trash2,
  User,
  X,
  XCircle,
} from 'lucide-vue-next'
import { extractApiError, inventoryApi, membersApi, safetyApi } from '@/api'
import { getExpiryMeta } from '@/lib/expiry'
import { usePreferences } from '@/composables/usePreferences'
import {
  UiBadge,
  UiButton,
  UiCard,
  UiConfirmDialog,
  UiEmptyState,
  UiInput,
  UiSheet,
  UiSkeleton,
} from '@/components/ui'

const route = useRoute()
const { preferences } = usePreferences()

const DEMO_PRESETS = [
  {
    id: 'demo-dup',
    label: '999+泰诺 重复伤肝',
    medPrefixes: ['999感冒灵', '泰诺'],
    memberName: '爸爸',
    dotClass: 'bg-rose-500',
    activeDotClass: 'bg-rose-400',
  },
  {
    id: 'demo-ddi',
    label: '头孢+藿香 双硫仑',
    medPrefixes: ['头孢克肟', '藿香正气水'],
    memberName: '爸爸',
    dotClass: 'bg-rose-500',
    activeDotClass: 'bg-rose-400',
  },
  {
    id: 'demo-contra',
    label: '爷爷+阿司匹林+布洛芬',
    medPrefixes: ['阿司匹林', '布洛芬'],
    memberName: '爷爷',
    dotClass: 'bg-amber-500',
    activeDotClass: 'bg-amber-400',
  },
  {
    id: 'demo-safe',
    label: '蒙脱石散 安全对照',
    medPrefixes: ['蒙脱石散'],
    memberName: '爸爸',
    dotClass: 'bg-emerald-500',
    activeDotClass: 'bg-emerald-400',
  },
]

const PIPELINE_DEFS = [
  { key: 'EXPIRY', code: '01', step: '第0层', label: '效期拦截' },
  { key: 'DUPLICATE_INGREDIENT', code: '02', step: '第1层', label: '成分叠加' },
  { key: 'DDI', code: '03', step: '第2层', label: '配伍禁忌' },
  { key: 'PATIENT_CONTRAINDICATION', code: '04', step: '第3层', label: '人群禁忌' },
]

const members = ref([])
const inventory = ref([])
const initialLoading = ref(false)
const initError = ref('')

const selectedMemberId = ref(null)
const selectedItemIds = ref([])
const medSearch = ref('')
const preselectNotice = ref('')
const activeDemoId = ref(null)

const checking = ref(false)
const result = ref(null)
const reportRunId = ref(0)
const reportCardRef = ref(null)

const copied = ref(false)
let copyTimer = null
let reportScrollTimer = null

const logs = ref([])
const logsLoading = ref(false)
const clearingLogs = ref(false)
const clearLogsDialogOpen = ref(false)
const pendingDeleteLog = ref(null)
const deletingLogId = ref(null)

// DDI Knowledge Base Sheet state
const ddiDrawerVisible = ref(false)
const ddiRules = ref([])
const ddiLoading = ref(false)
const ddiError = ref('')
const ddiSearch = ref('')
const ddiSeverityFilter = ref('ALL')

const activeMember = computed(() =>
  members.value.find((m) => m.id === selectedMemberId.value) || null,
)

const isMemberLayerSkipped = computed(() =>
  Boolean(result.value && (result.value.member_layer_skipped || !result.value.member_name)),
)

const filteredInventory = computed(() => {
  const kw = medSearch.value.trim().toLowerCase()
  if (!kw) return inventory.value
  return inventory.value.filter((item) => {
    const med = item.medicine || {}
    if ((med.name || '').toLowerCase().includes(kw)) return true
    if ((med.generic_name || '').toLowerCase().includes(kw)) return true
    if ((item.location || '').toLowerCase().includes(kw)) return true
    return (med.ingredients || []).some(
      (ing) =>
        (ing.name || '').toLowerCase().includes(kw) ||
        (ing.category || '').toLowerCase().includes(kw),
    )
  })
})

const pipelineStages = computed(() => {
  if (checking.value) {
    return PIPELINE_DEFS.map((def) => ({
      ...def,
      state: 'scanning',
      symbol: '…',
      statusText: '校验中',
    }))
  }
  if (!result.value) {
    return PIPELINE_DEFS.map((def) => ({
      ...def,
      state: 'idle',
      symbol: '○',
      statusText: '待检',
    }))
  }
  const warnings = result.value.warnings || []
  return PIPELINE_DEFS.map((def) => {
    if (def.key === 'PATIENT_CONTRAINDICATION' && isMemberLayerSkipped.value) {
      return { ...def, state: 'skipped', symbol: '—', statusText: '已跳过' }
    }
    const matched = warnings.filter((w) => w.layer === def.key)
    if (matched.some((w) => w.severity === 'HIGH')) {
      return { ...def, state: 'danger', symbol: '✕', statusText: `拦截 ${matched.length}` }
    }
    if (matched.length > 0) {
      return { ...def, state: 'warning', symbol: '⚠', statusText: `提醒 ${matched.length}` }
    }
    return { ...def, state: 'safe', symbol: '✓', statusText: '通过' }
  })
})

const sortedWarnings = computed(() => {
  const list = result.value?.warnings || []
  const rank = (severity) => (severity === 'HIGH' ? 0 : severity === 'MEDIUM' ? 1 : 2)
  return [...list].sort((a, b) => rank(a.severity) - rank(b.severity))
})

const selectedItems = computed(() => {
  const idSet = new Set(selectedItemIds.value)
  return inventory.value.filter((item) => idSet.has(item.id))
})

const relatedBoxConflicts = computed(() => {
  if (selectedItems.value.length === 0 || inventory.value.length === 0) return []
  const selectedIdSet = new Set(selectedItemIds.value)
  const rules = ddiRules.value || []
  const findings = []

  for (const candidate of inventory.value) {
    if (selectedIdSet.has(candidate.id)) continue
    if (candidate.status === 'USED_UP') continue
    const candIngNames = (candidate.medicine?.ingredients || [])
      .map((i) => String(i?.name || '').trim())
      .filter(Boolean)
    if (candIngNames.length === 0) continue
    const candIngSet = new Set(candIngNames)

    const reasons = []
    const seenReasonKeys = new Set()

    for (const sel of selectedItems.value) {
      const selName = sel.medicine?.name || '已选药品'
      const selIngNames = (sel.medicine?.ingredients || [])
        .map((i) => String(i?.name || '').trim())
        .filter(Boolean)

      // Layer 1: Shared active ingredients (duplicate ingredient risk)
      const shared = [...new Set(selIngNames.filter((name) => candIngSet.has(name)))]
      if (shared.length > 0) {
        const key = `DUP:${shared.sort().join('|')}`
        if (!seenReasonKeys.has(key)) {
          seenReasonKeys.add(key)
          reasons.push({
            layer: 'DUPLICATE_INGREDIENT',
            layerLabel: '成分叠加',
            severity: 'HIGH',
            title: `共同含有「${shared.join('、')}」`,
            detail: `与已选「${selName}」存在重复有效成分，同服易致剂量叠加超标`,
            advice: '避免同时服用含相同有效成分的复方药品，请先点击「加入联合检测」核算日安全极量。',
          })
        }
      }

      // Layer 2: Deterministic DDI rules
      const selIngSet = new Set(selIngNames)
      for (const rule of rules) {
        const a = String(rule.ingredient_a || '').trim()
        const b = String(rule.ingredient_b || '').trim()
        let pairText = ''
        if (selIngSet.has(a) && candIngSet.has(b)) {
          pairText = `${selName}（含${a}）↔ ${candidate.medicine?.name}（含${b}）`
        } else if (selIngSet.has(b) && candIngSet.has(a)) {
          pairText = `${selName}（含${b}）↔ ${candidate.medicine?.name}（含${a}）`
        }
        if (pairText) {
          const key = `DDI:${rule.id}:${pairText}`
          if (!seenReasonKeys.has(key)) {
            seenReasonKeys.add(key)
            reasons.push({
              layer: 'DDI',
              layerLabel: '配伍禁忌',
              severity: rule.severity === 'HIGH' ? 'HIGH' : 'MEDIUM',
              title: rule.reaction_name || '存在配伍禁忌',
              detail: pairText,
              advice: rule.advice || '',
            })
          }
        }
      }
    }

    if (reasons.length > 0) {
      reasons.sort((a, b) => (a.severity === 'HIGH' ? 0 : 1) - (b.severity === 'HIGH' ? 0 : 1))
      const maxSeverity = reasons.some((r) => r.severity === 'HIGH') ? 'HIGH' : 'MEDIUM'
      findings.push({
        item: candidate,
        maxSeverity,
        reasons,
      })
    }
  }

  return findings.sort((a, b) => {
    const sevDiff = (a.maxSeverity === 'HIGH' ? 0 : 1) - (b.maxSeverity === 'HIGH' ? 0 : 1)
    if (sevDiff !== 0) return sevDiff
    return b.reasons.length - a.reasons.length
  })
})

const relatedBoxConflictMap = computed(() => {
  const map = new Map()
  for (const entry of relatedBoxConflicts.value) {
    map.set(entry.item.id, entry)
  }
  return map
})

const externalDdiReminders = computed(() => {
  if (selectedItems.value.length !== 1) return []
  const selIngSet = new Set(
    (selectedItems.value[0].medicine?.ingredients || [])
      .map((i) => String(i?.name || '').trim())
      .filter(Boolean),
  )
  if (selIngSet.size === 0) return []
  const reminders = []
  const seen = new Set()
  for (const rule of ddiRules.value || []) {
    const a = String(rule.ingredient_a || '').trim()
    const b = String(rule.ingredient_b || '').trim()
    let otherIngredient = ''
    if (selIngSet.has(a) && !selIngSet.has(b)) otherIngredient = b
    else if (selIngSet.has(b) && !selIngSet.has(a)) otherIngredient = a
    if (otherIngredient && !seen.has(`${otherIngredient}:${rule.reaction_name}`)) {
      seen.add(`${otherIngredient}:${rule.reaction_name}`)
      reminders.push({
        otherIngredient,
        reaction_name: rule.reaction_name,
        severity: rule.severity,
      })
    }
  }
  return reminders
})

const ddiRulesCount = computed(() => ddiRules.value.length || 18)
const ddiHighCount = computed(() => ddiRules.value.filter((r) => r.severity === 'HIGH').length)
const ddiMediumCount = computed(() => ddiRules.value.filter((r) => r.severity !== 'HIGH').length)

const ddiFilterTabs = computed(() => [
  { value: 'ALL', label: '全部', count: ddiRules.value.length },
  { value: 'HIGH', label: '高危', count: ddiHighCount.value },
  { value: 'MEDIUM', label: '中危', count: ddiMediumCount.value },
])

const filteredDdiRules = computed(() => {
  const kw = ddiSearch.value.trim().toLowerCase()
  return ddiRules.value.filter((rule) => {
    if (ddiSeverityFilter.value === 'HIGH' && rule.severity !== 'HIGH') return false
    if (ddiSeverityFilter.value === 'MEDIUM' && rule.severity === 'HIGH') return false
    if (!kw) return true
    return [rule.ingredient_a, rule.ingredient_b, rule.reaction_name, rule.advice]
      .filter(Boolean)
      .some((field) => String(field).toLowerCase().includes(kw))
  })
})

function ageGroupLabel(group) {
  return (
    {
      adult: '成人',
      child: '儿童',
      elder: '老人',
      pregnant: '孕期',
    }[group] ||
    group ||
    '成员'
  )
}

function memberTooltip(m) {
  const parts = [m.name, ageGroupLabel(m.age_group)]
  if (m.allergies?.length) parts.push(`过敏：${m.allergies.join('、')}`)
  if (m.chronic_diseases?.length) parts.push(`慢病：${m.chronic_diseases.join('、')}`)
  return parts.join(' · ')
}

function isItemSelected(id) {
  return selectedItemIds.value.includes(id)
}

function toggleItem(id) {
  activeDemoId.value = null
  if (selectedItemIds.value.includes(id)) {
    selectedItemIds.value = selectedItemIds.value.filter((x) => x !== id)
  } else {
    selectedItemIds.value = [...selectedItemIds.value, id]
  }
}

function selectMember(id) {
  activeDemoId.value = null
  selectedMemberId.value = id
}

function clearSelectedItems() {
  activeDemoId.value = null
  selectedItemIds.value = []
}

function isDuplicateDose(d) {
  return Boolean(d.is_duplicate) || (d.involved_medicines?.length || 0) > 1
}

function doseFrequencyPerDay(d) {
  const parsed = Number(d?.estimated_doses_per_day)
  return Number.isFinite(parsed) && parsed > 0 ? parsed : 3
}

function hasAdjustedDoseCap(d) {
  const adjusted = Number(d?.adjusted_max_daily_dose_mg)
  const base = Number(d?.max_daily_dose_mg)
  return Number.isFinite(adjusted) && adjusted > 0 && adjusted !== base
}

function doseCapTooltip(d) {
  const freq = doseFrequencyPerDay(d)
  if (hasAdjustedDoseCap(d)) {
    return `按一日 ${freq} 次估算 · 人群调整日极量 ${d.adjusted_max_daily_dose_mg}mg（成人日极量 ${d.max_daily_dose_mg}mg）`
  }
  return `按一日 ${freq} 次估算 · 成人日极量 ${d.max_daily_dose_mg}mg`
}

function doseBarFillClass(ratioPct) {
  const pct = Number(ratioPct) || 0
  if (pct >= 100) return 'bg-rose-600 dark:bg-rose-500'
  if (pct >= 75) return 'bg-amber-500 dark:bg-amber-400'
  return 'bg-emerald-600 dark:bg-emerald-500'
}

function doseRatioTextClass(ratioPct) {
  const pct = Number(ratioPct) || 0
  if (pct >= 100) return 'text-rose-600 dark:text-rose-400'
  if (pct >= 75) return 'text-amber-600 dark:text-amber-400'
  return 'text-zinc-900 dark:text-zinc-100'
}

function stageCardClass(state) {
  if (state === 'danger') {
    return 'border-rose-200/90 bg-rose-50/45 dark:border-rose-900/60 dark:bg-rose-950/25'
  }
  if (state === 'warning') {
    return 'border-amber-200/90 bg-amber-50/45 dark:border-amber-900/60 dark:bg-amber-950/25'
  }
  if (state === 'safe') {
    return 'border-emerald-200/70 bg-emerald-50/30 dark:border-emerald-900/50 dark:bg-emerald-950/20'
  }
  if (state === 'scanning') {
    return 'border-zinc-300 bg-zinc-50/80 dark:border-zinc-700 dark:bg-zinc-900/60'
  }
  if (state === 'skipped') {
    return 'border-zinc-200/80 bg-zinc-50/70 dark:border-zinc-800 dark:bg-zinc-900/50'
  }
  return 'border-zinc-200/80 bg-white dark:border-zinc-800 dark:bg-[#111113]'
}

function stageStatusTextClass(state) {
  if (state === 'danger') return 'text-rose-600 dark:text-rose-400'
  if (state === 'warning') return 'text-amber-600 dark:text-amber-400'
  if (state === 'safe') return 'text-emerald-600 dark:text-emerald-400'
  if (state === 'scanning') return 'text-zinc-700 dark:text-zinc-300'
  if (state === 'skipped') return 'text-zinc-500 dark:text-zinc-400'
  return 'text-zinc-400 dark:text-zinc-400'
}

function verdictCardClass(level) {
  if (level === 'HIGH') {
    return 'border-rose-200/90 bg-rose-50/50 dark:border-rose-900/60 dark:bg-rose-950/30'
  }
  if (level === 'MEDIUM') {
    return 'border-amber-200/90 bg-amber-50/50 dark:border-amber-900/60 dark:bg-amber-950/30'
  }
  return 'border-emerald-200/90 bg-emerald-50/50 dark:border-emerald-900/60 dark:bg-emerald-950/30'
}

function verdictIconBoxClass(level) {
  if (level === 'HIGH') {
    return 'border-rose-200/90 bg-white text-rose-600 dark:border-rose-900/70 dark:bg-rose-950/60 dark:text-rose-400'
  }
  if (level === 'MEDIUM') {
    return 'border-amber-200/90 bg-white text-amber-600 dark:border-amber-900/70 dark:bg-amber-950/60 dark:text-amber-400'
  }
  return 'border-emerald-200/90 bg-white text-emerald-600 dark:border-emerald-900/70 dark:bg-emerald-950/60 dark:text-emerald-400'
}

function verdictTitleClass(level) {
  if (level === 'HIGH') return 'text-rose-950 dark:text-rose-100'
  if (level === 'MEDIUM') return 'text-amber-950 dark:text-amber-100'
  return 'text-emerald-950 dark:text-emerald-100'
}

function verdictHeadline(level) {
  if (level === 'HIGH') return '高危冲突 · 严禁同服'
  if (level === 'MEDIUM') return '中危提示 · 谨慎联用'
  return '未发现已知规则冲突 · 仍请核对说明书'
}

function layerShortLabel(layer) {
  return (
    {
      EXPIRY: '第0层 · 效期拦截',
      DUPLICATE_INGREDIENT: '第1层 · 成分叠加',
      DDI: '第2层 · 配伍禁忌',
      PATIENT_CONTRAINDICATION: '第3层 · 人群禁忌',
    }[layer] || layer
  )
}

function logLevelVariant(level) {
  if (level === 'HIGH') return 'danger'
  if (level === 'MEDIUM') return 'warning'
  return 'safe'
}

function logLevelLabel(level) {
  if (level === 'HIGH') return '高危拦截'
  if (level === 'MEDIUM') return '中危提示'
  return '未见冲突'
}

function formatTime(iso) {
  if (!iso) return '-'
  return String(iso).replace('T', ' ').slice(0, 19)
}

async function loadLogs() {
  logsLoading.value = true
  try {
    logs.value = await safetyApi.listLogs(10)
  } catch {
    // Keep existing logs untouched on transient network error
  } finally {
    logsLoading.value = false
  }
}

async function loadDdiRules(showError = false) {
  if (ddiLoading.value) return
  ddiLoading.value = true
  ddiError.value = ''
  try {
    const data = await safetyApi.listDdiRules()
    ddiRules.value = Array.isArray(data) ? data : []
  } catch (err) {
    if (showError) {
      ddiError.value = extractApiError(err, '配伍禁忌知识库加载失败，请检查后端服务后重试')
    }
  } finally {
    ddiLoading.value = false
  }
}

function openDdiDrawer() {
  ddiDrawerVisible.value = true
  if (ddiRules.value.length === 0) {
    loadDdiRules(true)
  }
}

function scrollToReportIfMobile(withTransitionRetry = false) {
  if (typeof window === 'undefined' || window.innerWidth >= 1024) return
  const doScroll = () => {
    const el = reportCardRef.value
    if (!el || typeof el.getBoundingClientRect !== 'function') return
    const rect = el.getBoundingClientRect()
    const top = Math.max(0, window.scrollY + rect.top - 76)
    window.scrollTo({ top, behavior: 'smooth' })
  }
  nextTick(() => {
    doScroll()
    if (withTransitionRetry) {
      if (reportScrollTimer) clearTimeout(reportScrollTimer)
      reportScrollTimer = setTimeout(doScroll, 240)
    }
  })
}

async function addConflictingItemAndRecheck(itemId) {
  if (!itemId || checking.value) return
  activeDemoId.value = null
  if (!selectedItemIds.value.includes(itemId)) {
    selectedItemIds.value = [...selectedItemIds.value, itemId]
  }
  await runCheck({ scrollOnMobile: true })
}

async function addAllConflictingAndRecheck() {
  if (checking.value || relatedBoxConflicts.value.length === 0) return
  activeDemoId.value = null
  const merged = new Set(selectedItemIds.value)
  for (const entry of relatedBoxConflicts.value) {
    merged.add(entry.item.id)
  }
  selectedItemIds.value = [...merged]
  await runCheck({ scrollOnMobile: true })
}

function applyRoutePreselection() {
  const rawMemberId = route.query.member_id
  const rawItemId = route.query.item_id
  const rawLogMeds = route.query.log_meds
  const rawLogMember = route.query.log_member
  let preselectedMedName = ''
  let hasPreselectedItem = false

  const hasMemberParam =
    rawMemberId !== undefined && rawMemberId !== null && String(rawMemberId).trim() !== ''
  const hasItemParam =
    rawItemId !== undefined && rawItemId !== null && String(rawItemId).trim() !== ''
  const hasLogMedsParam =
    rawLogMeds !== undefined && rawLogMeds !== null && String(rawLogMeds).trim() !== ''

  if (hasLogMedsParam) {
    const names = String(rawLogMeds)
      .split('|')
      .map((s) => s.trim())
      .filter(Boolean)
    const matchedIds = []
    for (const name of names) {
      const found = inventory.value.find((it) => it.medicine?.name === name)
      if (found && !matchedIds.includes(found.id)) {
        matchedIds.push(found.id)
      }
    }
    if (matchedIds.length > 0) {
      activeDemoId.value = null
      selectedItemIds.value = matchedIds
      const logMemberName = String(rawLogMember || '').trim()
      if (logMemberName) {
        const matchedMember = members.value.find((m) => m.name === logMemberName)
        selectedMemberId.value = matchedMember ? matchedMember.id : null
      } else {
        selectedMemberId.value = null
      }
      preselectNotice.value = `已载入历史检测记录（${names.join(' + ')}）并重新生成完整报告`
      return true
    }
  }

  if (hasMemberParam) {
    const parsedMember = Number.parseInt(String(rawMemberId), 10)
    if (Number.isFinite(parsedMember) && members.value.some((m) => m.id === parsedMember)) {
      selectedMemberId.value = parsedMember
    }
  } else if (hasItemParam) {
    const prefId = preferences.defaultMemberId
    selectedMemberId.value =
      prefId !== null && members.value.some((m) => m.id === prefId) ? prefId : null
  } else if (selectedMemberId.value === null && preferences.defaultMemberId !== null) {
    if (members.value.some((m) => m.id === preferences.defaultMemberId)) {
      selectedMemberId.value = preferences.defaultMemberId
    }
  }

  if (hasItemParam) {
    const parsedItem = Number.parseInt(String(rawItemId), 10)
    const matchedItem = inventory.value.find((it) => it.id === parsedItem)
    if (matchedItem) {
      activeDemoId.value = null
      selectedItemIds.value = [matchedItem.id]
      preselectedMedName = matchedItem.medicine?.name || ''
      hasPreselectedItem = true
    }
  }

  if (preselectedMedName) {
    const conflictCount = relatedBoxConflicts.value.length
    preselectNotice.value =
      conflictCount > 0
        ? `已预选「${preselectedMedName}」，并自动筛出药箱内 ${conflictCount} 种存在同服冲突的药品，可在报告中一键加入联合检测`
        : `已预选「${preselectedMedName}」并自动执行核验，可继续勾选拟同服的其他药品再次检测`
  }

  return hasPreselectedItem
}

async function loadData() {
  initialLoading.value = true
  initError.value = ''
  try {
    const [mList, invList] = await Promise.all([
      membersApi.list(),
      inventoryApi.list(),
      loadDdiRules(false),
    ])
    members.value = mList
    inventory.value = invList
    const shouldAutoCheck = applyRoutePreselection()
    await loadLogs()
    if (shouldAutoCheck && selectedItemIds.value.length > 0) {
      await runCheck({ scrollOnMobile: true, withTransitionRetry: true })
    }
  } catch (err) {
    initError.value = extractApiError(err, '药箱与成员数据加载失败，请检查网络连接后重试')
  } finally {
    initialLoading.value = false
  }
}

// Synchronous stale-result reset whenever selection changes
let revision = 0
watch(
  [selectedItemIds, selectedMemberId],
  () => {
    revision++
    checking.value = false
    result.value = null
  },
  { flush: 'sync', deep: true },
)

watch(
  () => [route.query.member_id, route.query.item_id, route.query.log_meds, route.query.log_member],
  async () => {
    if (inventory.value.length > 0 || members.value.length > 0) {
      const shouldAutoCheck = applyRoutePreselection()
      if (shouldAutoCheck && selectedItemIds.value.length > 0) {
        await runCheck({ scrollOnMobile: true, withTransitionRetry: true })
      }
    }
  },
)

async function runCheck(options = {}) {
  const { scrollOnMobile = true, withTransitionRetry = false } =
    options && typeof options === 'object' && !('isTrusted' in options) ? options : {}
  if (selectedItemIds.value.length === 0) {
    toast.warning('请至少勾选 1 种药品后再开始检测')
    return
  }
  const request = ++revision
  result.value = null
  checking.value = true
  try {
    const report = await safetyApi.checkConflict(selectedMemberId.value, selectedItemIds.value)
    if (request === revision) {
      result.value = report
      reportRunId.value++
      if (scrollOnMobile) {
        scrollToReportIfMobile(withTransitionRetry)
      }
      await loadLogs()
    }
  } catch (err) {
    if (request === revision) {
      toast.error(extractApiError(err, '安全冲突检测请求失败，请检查网络连接后重试'))
    }
  } finally {
    if (request === revision) checking.value = false
  }
}

async function applyDemo(preset) {
  medSearch.value = ''
  preselectNotice.value = ''
  const member = members.value.find((m) => m.name.includes(preset.memberName))
  const matchedIds = []
  for (const prefix of preset.medPrefixes) {
    const found = inventory.value.find((it) => it.medicine?.name?.includes(prefix))
    if (found) matchedIds.push(found.id)
  }
  if (!member || matchedIds.length !== preset.medPrefixes.length) {
    activeDemoId.value = null
    selectedMemberId.value = member ? member.id : null
    selectedItemIds.value = []
    toast.warning(
      `演示资料不完整，请检查成员和库存：${[preset.memberName, ...preset.medPrefixes].join('、')}`,
    )
    return
  }
  activeDemoId.value = preset.id
  selectedMemberId.value = member.id
  selectedItemIds.value = matchedIds
  await runCheck()
}

function buildReportPlainText() {
  if (!result.value) return ''
  const r = result.value
  const levelText = verdictHeadline(r.overall_level)

  const lines = [
    '【MedGuard 家庭智能药箱 · 四阶确定性安全检测报告】',
    `检测结论：${levelText}`,
    `检测对象：${r.member_name || '未指定成员'}`,
    `涉及药品：${(r.checked_medicines || []).join(' + ')}`,
    `四阶引擎状态：${pipelineStages.value.map((s) => `${s.step}${s.label}[${s.symbol}${s.statusText}]`).join(' → ')}`,
  ]

  if (isMemberLayerSkipped.value) {
    lines.push('个体禁忌说明：未指定家庭成员，已跳过第 3 层个体过敏与慢病禁忌校验')
  }

  if (r.dose_summaries?.length) {
    lines.push('', '【有效成分日安全极量监测】')
    for (const d of r.dose_summaries) {
      const dup = isDuplicateDose(d) ? ' [叠加]' : ''
      const freq = doseFrequencyPerDay(d)
      const capDesc = hasAdjustedDoseCap(d)
        ? `人群调整日极量 ${d.adjusted_max_daily_dose_mg}mg（成人 ${d.max_daily_dose_mg}mg）`
        : `成人日极量 ${d.max_daily_dose_mg}mg`
      lines.push(
        `- ${d.ingredient_name}${dup}：单份 ${d.total_unit_dose_mg}mg，按一日 ${freq} 次估算，占${capDesc}的 ${d.daily_3x_ratio_pct}%`,
      )
    }
  }

  if (sortedWarnings.value.length) {
    lines.push('', `【风险拦截明细（共 ${sortedWarnings.value.length} 项）】`)
    sortedWarnings.value.forEach((w, i) => {
      lines.push(`${i + 1}. [${layerShortLabel(w.layer)}] ${w.title}`)
      lines.push(`   详情：${w.detail}`)
      lines.push(`   处置建议：${w.advice}`)
    })
  } else {
    lines.push('', '【风险拦截明细】未发现冲突风险项。')
  }

  if (r.disclaimer) {
    lines.push('', `免责声明：${r.disclaimer}`)
  }
  return lines.join('\n')
}

async function copySafetyReport() {
  const text = buildReportPlainText()
  if (!text) return
  try {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      await navigator.clipboard.writeText(text)
    } else {
      const ta = document.createElement('textarea')
      ta.value = text
      ta.style.position = 'fixed'
      ta.style.opacity = '0'
      document.body.appendChild(ta)
      ta.select()
      document.execCommand('copy')
      document.body.removeChild(ta)
    }
    copied.value = true
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copied.value = false
    }, 2000)
    toast.success('安全检测报告已复制到剪贴板')
  } catch {
    toast.warning('剪贴板复制失败，请检查浏览器权限')
  }
}

function requestDeleteLog(row) {
  pendingDeleteLog.value = row
}

async function confirmDeleteLog() {
  const target = pendingDeleteLog.value
  if (!target || deletingLogId.value !== null) return
  deletingLogId.value = target.id
  try {
    await safetyApi.deleteLog(target.id)
    logs.value = logs.value.filter((item) => item.id !== target.id)
    pendingDeleteLog.value = null
    toast.success('已删除该条检测留痕')
  } catch (err) {
    if (err?.response?.status === 404) {
      logs.value = logs.value.filter((item) => item.id !== target.id)
      pendingDeleteLog.value = null
      toast.info('该条记录已不存在，列表已同步')
    } else {
      toast.error(extractApiError(err, '删除记录失败，请重试'))
    }
  } finally {
    deletingLogId.value = null
  }
}

async function confirmClearLogs() {
  if (clearingLogs.value || logs.value.length === 0) return
  clearingLogs.value = true
  try {
    await safetyApi.clearLogs()
    logs.value = []
    clearLogsDialogOpen.value = false
    toast.success('已清空所有安全检测留痕记录')
  } catch (err) {
    toast.error(extractApiError(err, '清空记录失败，请重试'))
  } finally {
    clearingLogs.value = false
  }
}

onMounted(() => {
  loadData()
})

onBeforeUnmount(() => {
  if (copyTimer) clearTimeout(copyTimer)
  if (reportScrollTimer) clearTimeout(reportScrollTimer)
})
</script>
