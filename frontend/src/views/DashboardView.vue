<template>
  <div class="space-y-5">
    <!-- Error Alert -->
    <UiCard
      v-if="failed"
      padding="md"
      class="border-rose-200/90 bg-rose-50/70 dark:border-rose-900/60 dark:bg-rose-950/30"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="flex items-start gap-3">
          <AlertCircle class="mt-0.5 h-4.5 w-4.5 shrink-0 text-rose-600 dark:text-rose-400" />
          <div class="min-w-0">
            <h2 class="text-sm font-semibold text-rose-950 dark:text-rose-100">
              看板数据加载失败
            </h2>
            <p class="mt-0.5 text-xs text-rose-700/90 dark:text-rose-300/85">
              {{ errorMessage || '请检查后端服务状态后重试，规则引擎恢复后即可正常展示药箱态势。' }}
            </p>
          </div>
        </div>
        <UiButton
          variant="outline"
          size="sm"
          class="shrink-0 self-start border-rose-200 bg-white text-rose-700 hover:bg-rose-50 sm:self-center dark:border-rose-800/70 dark:bg-rose-950/60 dark:text-rose-200 dark:hover:bg-rose-900/60"
          @click="loadSummary"
        >
          立即重新加载
        </UiButton>
      </div>
    </UiCard>

    <!-- Initial Loading Skeleton -->
    <template v-if="initialLoading">
      <div class="flex items-center justify-between gap-3">
        <UiSkeleton class="h-4 w-56 sm:w-80" />
        <UiSkeleton class="h-8 w-16" rounded="lg" />
      </div>

      <div class="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        <UiCard v-for="n in 4" :key="n" padding="sm" class="space-y-3 sm:p-5">
          <div class="flex items-center justify-between">
            <UiSkeleton class="h-3.5 w-16" />
            <UiSkeleton class="h-4 w-4" rounded="sm" />
          </div>
          <UiSkeleton class="h-8 w-14" />
          <UiSkeleton class="h-3 w-24" />
        </UiCard>
      </div>

      <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <UiCard class="lg:col-span-7" padding="md">
          <UiSkeleton class="mb-5 h-4 w-32" />
          <div class="flex flex-col gap-5 sm:flex-row sm:items-center">
            <UiSkeleton class="h-24 w-24 shrink-0" rounded="full" />
            <div class="flex-1 space-y-3">
              <UiSkeleton class="h-2 w-full" rounded="full" />
              <div class="grid grid-cols-3 gap-3">
                <UiSkeleton class="h-10 w-full" />
                <UiSkeleton class="h-10 w-full" />
                <UiSkeleton class="h-10 w-full" />
              </div>
            </div>
          </div>
        </UiCard>

        <UiCard class="lg:col-span-5" padding="md">
          <UiSkeleton class="mb-4 h-4 w-28" />
          <div class="grid grid-cols-2 gap-2.5">
            <UiSkeleton v-for="n in 4" :key="n" class="h-24 w-full" rounded="xl" />
          </div>
        </UiCard>
      </div>

      <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <UiCard class="lg:col-span-7" padding="md">
          <UiSkeleton class="mb-4 h-4 w-40" />
          <div class="space-y-3">
            <UiSkeleton v-for="n in 4" :key="n" class="h-11 w-full" rounded="lg" />
          </div>
        </UiCard>

        <UiCard class="lg:col-span-5" padding="md">
          <UiSkeleton class="mb-4 h-4 w-32" />
          <div class="space-y-4">
            <UiSkeleton v-for="n in 3" :key="n" class="h-14 w-full" rounded="lg" />
          </div>
        </UiCard>
      </div>
    </template>

    <!-- Main Dashboard Content -->
    <template v-else-if="!failed">
      <!-- Quiet Top Meta Summary Row -->
      <div class="flex items-center justify-between gap-2">
        <p
          class="flex min-w-0 flex-1 flex-wrap items-center gap-x-1.5 gap-y-0.5 text-xs leading-relaxed text-zinc-500 sm:text-[13px] dark:text-zinc-400"
        >
          <span class="whitespace-nowrap">
            知识库
            <strong class="num-tabular font-semibold text-zinc-800 dark:text-zinc-200">{{
              catalogCount
            }}</strong>
            种药
          </span>
          <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
          <span class="whitespace-nowrap">
            <strong class="num-tabular font-semibold text-zinc-800 dark:text-zinc-200">{{
              ddiRulesCount
            }}</strong>
            条配伍规则
          </span>
          <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
          <span class="whitespace-nowrap">
            累计拦截
            <strong
              class="num-tabular font-semibold"
              :class="
                highRiskCount > 0
                  ? 'text-rose-600 dark:text-rose-400'
                  : 'text-zinc-800 dark:text-zinc-200'
              "
            >
              {{ highRiskCount }}
            </strong>
            次
          </span>
        </p>

        <UiButton
          variant="ghost"
          size="sm"
          :disabled="refreshing"
          class="shrink-0 text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100"
          @click="loadSummary"
        >
          <RefreshCw
            class="h-3.5 w-3.5 shrink-0"
            :class="{ 'animate-spin': refreshing }"
            aria-hidden="true"
          />
          <span>刷新</span>
        </UiButton>
      </div>

      <!-- 4 Monochrome KPI Cards -->
      <div class="grid grid-cols-2 gap-3.5 lg:grid-cols-4">
        <UiCard
          as="button"
          type="button"
          padding="none"
          interactive
          class="group flex h-full w-full flex-col justify-between p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 sm:p-5 dark:focus-visible:ring-zinc-100/25"
          @click="router.push('/inventory')"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium text-zinc-500 sm:text-[13px] dark:text-zinc-400">
              在库药品
            </span>
            <Package
              class="h-4 w-4 shrink-0 text-zinc-400 transition-colors group-hover:text-zinc-600 dark:text-zinc-400 dark:group-hover:text-zinc-300"
              aria-hidden="true"
            />
          </div>
          <div
            class="num-tabular mt-2.5 text-2xl font-semibold tracking-tight text-zinc-950 sm:text-3xl dark:text-zinc-50"
          >
            {{ summary.total_items }}
          </div>
          <div class="mt-1.5 text-xs leading-snug text-zinc-500 dark:text-zinc-400">
            正常可用
            <span class="num-tabular font-medium text-zinc-700 dark:text-zinc-300">{{
              summary.normal_count
            }}</span>
            盒
          </div>
        </UiCard>

        <UiCard
          as="button"
          type="button"
          padding="none"
          interactive
          class="group flex h-full w-full flex-col justify-between p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 sm:p-5 dark:focus-visible:ring-zinc-100/25"
          title="点击查看并高亮全部临期预警药品"
          @click="goToStatusFilter('EXPIRING')"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium text-zinc-500 sm:text-[13px] dark:text-zinc-400">
              临期预警
            </span>
            <Clock
              class="h-4 w-4 shrink-0 text-zinc-400 transition-colors group-hover:text-zinc-600 dark:text-zinc-400 dark:group-hover:text-zinc-300"
              aria-hidden="true"
            />
          </div>
          <div
            class="num-tabular mt-2.5 text-2xl font-semibold tracking-tight sm:text-3xl"
            :class="
              summary.expiring_count > 0
                ? 'text-amber-600 dark:text-amber-400'
                : 'text-zinc-950 dark:text-zinc-50'
            "
          >
            {{ summary.expiring_count }}
          </div>
          <div
            class="mt-1.5 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-xs leading-snug text-zinc-500 dark:text-zinc-400"
          >
            <span class="whitespace-nowrap">30 天内到期</span>
            <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
            <span class="num-tabular whitespace-nowrap">
              7日内
              <span
                :class="
                  expiring7dCount > 0
                    ? 'font-medium text-amber-600 dark:text-amber-400'
                    : 'font-medium text-zinc-700 dark:text-zinc-300'
                "
              >
                {{ expiring7dCount }}
              </span>
              盒
            </span>
          </div>
        </UiCard>

        <UiCard
          as="button"
          type="button"
          padding="none"
          interactive
          class="group flex h-full w-full flex-col justify-between p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 sm:p-5 dark:focus-visible:ring-zinc-100/25"
          title="点击查看并高亮全部已过期禁用药品"
          @click="goToStatusFilter('EXPIRED')"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium text-zinc-500 sm:text-[13px] dark:text-zinc-400">
              已过期禁用
            </span>
            <Ban
              class="h-4 w-4 shrink-0 text-zinc-400 transition-colors group-hover:text-zinc-600 dark:text-zinc-400 dark:group-hover:text-zinc-300"
              aria-hidden="true"
            />
          </div>
          <div
            class="num-tabular mt-2.5 text-2xl font-semibold tracking-tight sm:text-3xl"
            :class="
              summary.expired_count > 0
                ? 'text-rose-600 dark:text-rose-400'
                : 'text-zinc-950 dark:text-zinc-50'
            "
          >
            {{ summary.expired_count }}
          </div>
          <div class="mt-1.5 text-xs leading-snug text-zinc-500 dark:text-zinc-400">
            系统自动拦截禁推
          </div>
        </UiCard>

        <UiCard
          as="button"
          type="button"
          padding="none"
          interactive
          class="group flex h-full w-full flex-col justify-between p-4 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 sm:p-5 dark:focus-visible:ring-zinc-100/25"
          @click="router.push('/members')"
        >
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium text-zinc-500 sm:text-[13px] dark:text-zinc-400">
              家庭成员
            </span>
            <Users
              class="h-4 w-4 shrink-0 text-zinc-400 transition-colors group-hover:text-zinc-600 dark:text-zinc-400 dark:group-hover:text-zinc-300"
              aria-hidden="true"
            />
          </div>
          <div
            class="num-tabular mt-2.5 text-2xl font-semibold tracking-tight text-zinc-950 sm:text-3xl dark:text-zinc-50"
          >
            {{ summary.member_count }}
          </div>
          <div class="mt-1.5 text-xs leading-snug text-zinc-500 dark:text-zinc-400">
            关联过敏与慢病禁忌
          </div>
        </UiCard>
      </div>

      <!-- Bento Row 1: Expiry Health Overview + Quick Entry Tiles -->
      <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <!-- Left (7 cols): Expiry Health Overview -->
        <UiCard class="flex h-full flex-col lg:col-span-7" padding="md">
          <template #header>
            <div class="flex items-center justify-between gap-3">
              <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                药箱效期健康态势
              </h2>
              <UiBadge :variant="healthBadgeVariant" size="sm" dot>
                {{ healthStatusLabel }}
              </UiBadge>
            </div>
          </template>

          <div class="flex flex-col gap-5 sm:flex-row sm:items-center sm:gap-6">
            <div class="flex justify-center sm:justify-start">
              <UiProgressRing
                :value="healthScore"
                :size="96"
                :stroke-width="8"
                :tone="healthRingTone"
              >
                <span
                  class="num-tabular text-xl font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
                >
                  {{ healthScore }}%
                </span>
                <span class="mt-0.5 text-[10px] font-medium text-zinc-400 dark:text-zinc-400">
                  健康度
                </span>
              </UiProgressRing>
            </div>

            <div class="min-w-0 flex-1 space-y-4">
              <!-- Slim 6px 3-segment expiry bar -->
              <div>
                <div class="mb-2 flex items-center justify-between text-xs text-zinc-500 dark:text-zinc-400">
                  <span>在库效期占比</span>
                  <span class="num-tabular">共 {{ activeTotal }} 盒</span>
                </div>
                <div
                  class="flex h-1.5 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800"
                  role="img"
                  :aria-label="healthAriaLabel"
                >
                  <div
                    v-if="healthRatios.normal > 0"
                    class="h-full bg-emerald-500 transition-all duration-500 dark:bg-emerald-500"
                    :style="{ width: `${healthRatios.normal}%` }"
                    :title="`正常可用：${summary.normal_count} 盒 (${healthRatios.normal}%)`"
                  />
                  <div
                    v-if="healthRatios.expiring > 0"
                    class="h-full bg-amber-500 transition-all duration-500 dark:bg-amber-400"
                    :style="{ width: `${healthRatios.expiring}%` }"
                    :title="`临期预警：${summary.expiring_count} 盒 (${healthRatios.expiring}%)`"
                  />
                  <div
                    v-if="healthRatios.expired > 0"
                    class="h-full bg-rose-500 transition-all duration-500 dark:bg-rose-500"
                    :style="{ width: `${healthRatios.expired}%` }"
                    :title="`已过期：${summary.expired_count} 盒 (${healthRatios.expired}%)`"
                  />
                </div>
              </div>

              <!-- Crisp 3-item Clickable Legend -->
              <div class="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  data-touch-exempt
                  class="group min-w-0 cursor-pointer rounded-lg p-1.5 -m-1.5 text-left transition-colors hover:bg-zinc-100/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/15 dark:hover:bg-zinc-800/70"
                  title="点击查看全部正常可用药品"
                  @click="goToStatusFilter('NORMAL')"
                >
                  <div class="flex items-center gap-1.5 text-xs text-zinc-500 group-hover:text-zinc-900 dark:text-zinc-400 dark:group-hover:text-zinc-100">
                    <span class="h-2 w-2 shrink-0 rounded-full bg-emerald-500" aria-hidden="true" />
                    <span class="truncate">正常可用</span>
                  </div>
                  <div class="mt-1 flex items-baseline gap-1">
                    <span
                      class="num-tabular text-sm font-semibold text-zinc-950 dark:text-zinc-50"
                    >
                      {{ summary.normal_count }}
                    </span>
                    <span class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-400">
                      {{ healthRatios.normal }}%
                    </span>
                  </div>
                </button>

                <button
                  type="button"
                  data-touch-exempt
                  class="group min-w-0 cursor-pointer rounded-lg p-1.5 -m-1.5 text-left transition-colors hover:bg-amber-50/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-500/25 dark:hover:bg-amber-950/35"
                  title="点击查看并高亮全部临期预警药品"
                  @click="goToStatusFilter('EXPIRING')"
                >
                  <div class="flex items-center gap-1.5 text-xs text-zinc-500 group-hover:text-amber-700 dark:text-zinc-400 dark:group-hover:text-amber-300">
                    <span
                      class="h-2 w-2 shrink-0 rounded-full bg-amber-500 dark:bg-amber-400"
                      aria-hidden="true"
                    />
                    <span class="truncate">临期预警</span>
                  </div>
                  <div class="mt-1 flex items-baseline gap-1">
                    <span
                      class="num-tabular text-sm font-semibold text-zinc-950 dark:text-zinc-50"
                    >
                      {{ summary.expiring_count }}
                    </span>
                    <span class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-400">
                      {{ healthRatios.expiring }}%
                    </span>
                  </div>
                </button>

                <button
                  type="button"
                  data-touch-exempt
                  class="group min-w-0 cursor-pointer rounded-lg p-1.5 -m-1.5 text-left transition-colors hover:bg-rose-50/80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-rose-500/25 dark:hover:bg-rose-950/35"
                  title="点击查看并高亮全部已过期药品"
                  @click="goToStatusFilter('EXPIRED')"
                >
                  <div class="flex items-center gap-1.5 text-xs text-zinc-500 group-hover:text-rose-700 dark:text-zinc-400 dark:group-hover:text-rose-300">
                    <span class="h-2 w-2 shrink-0 rounded-full bg-rose-500" aria-hidden="true" />
                    <span class="truncate">已过期</span>
                  </div>
                  <div class="mt-1 flex items-baseline gap-1">
                    <span
                      class="num-tabular text-sm font-semibold text-zinc-950 dark:text-zinc-50"
                    >
                      {{ summary.expired_count }}
                    </span>
                    <span class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-400">
                      {{ healthRatios.expired }}%
                    </span>
                  </div>
                </button>
              </div>
            </div>
          </div>

          <!-- Quiet Monochrome Location Pills -->
          <div
            v-if="locationEntries.length > 0 || summary.used_up_count > 0"
            class="mt-5 flex flex-wrap items-center gap-2 border-t border-zinc-100 pt-4 dark:border-zinc-800/80"
          >
            <span
              class="inline-flex items-center gap-1 text-xs text-zinc-400 dark:text-zinc-400"
            >
              <MapPin class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span>存放分布</span>
            </span>

            <button
              v-for="[loc, count] in locationEntries"
              :key="loc"
              type="button"
              data-touch-exempt
              class="inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-zinc-200/80 bg-zinc-50/80 px-2 py-0.5 text-xs text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/15 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
              :title="`点击查看「${loc}」中的全部药品`"
              @click="goToLocation(loc)"
            >
              <span>{{ loc }}</span>
              <strong class="num-tabular font-semibold text-zinc-900 dark:text-zinc-100">{{
                count
              }}</strong>
            </button>

            <span
              v-if="summary.used_up_count > 0"
              class="inline-flex items-center gap-1.5 rounded-md border border-zinc-200/60 bg-transparent px-2 py-0.5 text-xs text-zinc-400 dark:border-zinc-800/70 dark:text-zinc-400"
            >
              <span>已用完</span>
              <span class="num-tabular font-medium">{{ summary.used_up_count }}</span>
            </span>
          </div>
        </UiCard>

        <!-- Right (5 cols): Quick Entry 2x2 Minimal Tiles -->
        <UiCard class="flex h-full flex-col lg:col-span-5" padding="md">
          <template #header>
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                高频快捷入口
              </h2>
              <span class="text-xs text-zinc-400 dark:text-zinc-400">用药守护直达</span>
            </div>
          </template>

          <div class="grid grid-cols-2 gap-2.5">
            <!-- Primary Obsidian Highlight Tile -->
            <button
              type="button"
              class="group flex cursor-pointer flex-col justify-between rounded-xl border border-zinc-900 bg-zinc-900 p-3.5 text-left text-white shadow-[0_1px_2px_rgba(0,0,0,0.08)] transition-all duration-150 hover:bg-zinc-800 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/30 dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-950 dark:hover:bg-zinc-200 dark:focus-visible:ring-zinc-100/30"
              @click="router.push('/conflict')"
            >
              <div class="flex items-center justify-between gap-2">
                <ShieldAlert class="h-4.5 w-4.5 shrink-0" aria-hidden="true" />
                <ArrowUpRight
                  class="h-3.5 w-3.5 shrink-0 opacity-65 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:opacity-100"
                  aria-hidden="true"
                />
              </div>
              <div class="mt-3.5">
                <div class="text-[13px] font-semibold leading-snug sm:text-sm">
                  多药冲突检测
                </div>
                <div
                  class="mt-0.5 text-[11px] leading-snug text-zinc-300 dark:text-zinc-600"
                >
                  查重成分 · 配伍与禁忌
                </div>
              </div>
            </button>

            <button
              type="button"
              class="group flex cursor-pointer flex-col justify-between rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-3.5 text-left transition-all duration-150 hover:border-zinc-300 hover:bg-zinc-100/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 dark:border-zinc-800 dark:bg-zinc-900/50 dark:hover:border-zinc-700 dark:hover:bg-zinc-800/70 dark:focus-visible:ring-zinc-100/25"
              @click="router.push({ path: '/inventory', query: { action: 'add' } })"
            >
              <div class="flex items-center justify-between gap-2">
                <ScanLine
                  class="h-4.5 w-4.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                  aria-hidden="true"
                />
                <ArrowUpRight
                  class="h-3.5 w-3.5 shrink-0 text-zinc-400 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-zinc-700 dark:text-zinc-400 dark:group-hover:text-zinc-200"
                  aria-hidden="true"
                />
              </div>
              <div class="mt-3.5">
                <div
                  class="text-[13px] font-semibold leading-snug text-zinc-950 sm:text-sm dark:text-zinc-50"
                >
                  扫码 / OCR 入库
                </div>
                <div class="mt-0.5 text-[11px] leading-snug text-zinc-500 dark:text-zinc-400">
                  条码与效期拍照建档
                </div>
              </div>
            </button>

            <button
              type="button"
              class="group flex cursor-pointer flex-col justify-between rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-3.5 text-left transition-all duration-150 hover:border-zinc-300 hover:bg-zinc-100/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 dark:border-zinc-800 dark:bg-zinc-900/50 dark:hover:border-zinc-700 dark:hover:bg-zinc-800/70 dark:focus-visible:ring-zinc-100/25"
              @click="router.push('/symptom')"
            >
              <div class="flex items-center justify-between gap-2">
                <Stethoscope
                  class="h-4.5 w-4.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                  aria-hidden="true"
                />
                <ArrowUpRight
                  class="h-3.5 w-3.5 shrink-0 text-zinc-400 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-zinc-700 dark:text-zinc-400 dark:group-hover:text-zinc-200"
                  aria-hidden="true"
                />
              </div>
              <div class="mt-3.5">
                <div
                  class="text-[13px] font-semibold leading-snug text-zinc-950 sm:text-sm dark:text-zinc-50"
                >
                  按症状查可用药
                </div>
                <div class="mt-0.5 text-[11px] leading-snug text-zinc-500 dark:text-zinc-400">
                  自动排除过期与禁忌
                </div>
              </div>
            </button>

            <button
              type="button"
              class="group flex cursor-pointer flex-col justify-between rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-3.5 text-left transition-all duration-150 hover:border-zinc-300 hover:bg-zinc-100/70 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/20 dark:border-zinc-800 dark:bg-zinc-900/50 dark:hover:border-zinc-700 dark:hover:bg-zinc-800/70 dark:focus-visible:ring-zinc-100/25"
              @click="router.push('/members')"
            >
              <div class="flex items-center justify-between gap-2">
                <Users
                  class="h-4.5 w-4.5 shrink-0 text-zinc-700 dark:text-zinc-300"
                  aria-hidden="true"
                />
                <ArrowUpRight
                  class="h-3.5 w-3.5 shrink-0 text-zinc-400 transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-zinc-700 dark:text-zinc-400 dark:group-hover:text-zinc-200"
                  aria-hidden="true"
                />
              </div>
              <div class="mt-3.5">
                <div
                  class="text-[13px] font-semibold leading-snug text-zinc-950 sm:text-sm dark:text-zinc-50"
                >
                  家庭成员档案
                </div>
                <div class="mt-0.5 text-[11px] leading-snug text-zinc-500 dark:text-zinc-400">
                  过敏史与慢病禁忌
                </div>
              </div>
            </button>
          </div>
        </UiCard>
      </div>

      <!-- Bento Row 2: Expiring/Expired Alerts + Recent Safety Logs -->
      <div class="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <!-- Left (7 cols): Alert Items List -->
        <UiCard class="flex h-full flex-col lg:col-span-7" padding="none">
          <template #header>
            <div class="flex items-center justify-between gap-2">
              <div class="flex min-w-0 items-center gap-2">
                <h2
                  class="truncate text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
                >
                  临期与过期预警清单
                </h2>
                <UiBadge
                  v-if="summary.alert_items.length > 0"
                  :variant="summary.expired_count > 0 ? 'danger' : 'warning'"
                  size="sm"
                  class="num-tabular shrink-0"
                >
                  {{ summary.alert_items.length }} 项
                </UiBadge>
              </div>

              <UiButton
                variant="ghost"
                size="sm"
                class="shrink-0 text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
                @click="router.push('/inventory')"
              >
                去库存处理 →
              </UiButton>
            </div>
          </template>

          <UiEmptyState
            v-if="summary.alert_items.length === 0"
            :icon="CheckCircle2"
            compact
            title="当前药箱没有临期或过期药品"
            description="所有在库药品均处于有效期内，状态良好。"
          />

          <template v-else>
            <!-- Desktop Hairline 5-Column Table -->
            <div class="hidden overflow-x-auto md:block">
              <table class="w-full border-collapse text-left">
                <thead>
                  <tr
                    class="border-b border-zinc-100 text-[11px] font-medium text-zinc-400 dark:border-zinc-800/80 dark:text-zinc-400"
                  >
                    <th class="py-2.5 pr-2.5 pl-5 font-medium">药品名称</th>
                    <th class="px-2.5 py-2.5 font-medium whitespace-nowrap">存放位置</th>
                    <th class="px-2.5 py-2.5 font-medium whitespace-nowrap">有效期至</th>
                    <th class="px-2.5 py-2.5 font-medium whitespace-nowrap">状态</th>
                    <th class="py-2.5 pr-5 pl-2.5 font-medium whitespace-nowrap">处理建议</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-zinc-100 dark:divide-zinc-800/70">
                  <tr
                    v-for="row in summary.alert_items"
                    :key="row.id"
                    tabindex="0"
                    class="group/row cursor-pointer transition-colors hover:bg-zinc-50/80 focus-visible:bg-zinc-50 focus-visible:outline-none dark:hover:bg-zinc-800/40 dark:focus-visible:bg-zinc-800/40"
                    :title="`前往药箱定位「${row.medicine?.name || '该药品'}」`"
                    @click="goToAlertItem(row)"
                    @keydown.enter.prevent="goToAlertItem(row)"
                  >
                    <td class="max-w-[210px] py-3 pr-2.5 pl-5">
                      <div class="truncate text-sm font-medium text-zinc-950 dark:text-zinc-100">
                        {{ row.medicine?.name }}
                      </div>
                      <div class="mt-0.5 truncate text-xs text-zinc-400 dark:text-zinc-400">
                        {{ row.medicine?.specification || '-' }} · 批号 {{ row.batch_no || '-' }}
                      </div>
                    </td>
                    <td class="px-2.5 py-3 text-xs whitespace-nowrap text-zinc-600 dark:text-zinc-300">
                      {{ row.location || '-' }}
                    </td>
                    <td
                      class="num-tabular px-2.5 py-3 text-xs whitespace-nowrap text-zinc-600 dark:text-zinc-300"
                    >
                      {{ row.expiry_date }}
                    </td>
                    <td class="px-2.5 py-3 whitespace-nowrap">
                      <UiBadge
                        :variant="getExpiryMeta(row).badgeVariant"
                        size="sm"
                        dot
                        class="num-tabular"
                      >
                        {{ getExpiryMeta(row).label }}
                      </UiBadge>
                    </td>
                    <td class="py-3 pr-5 pl-2.5 text-xs whitespace-nowrap">
                      <div class="flex items-center justify-between gap-2">
                        <span
                          v-if="row.status === 'EXPIRED'"
                          class="font-medium text-rose-600 dark:text-rose-400"
                        >
                          严禁服用，立即清理
                        </span>
                        <span v-else class="font-medium text-amber-600 dark:text-amber-400">
                          即将到期，核对性状
                        </span>
                        <ChevronRight
                          class="h-3.5 w-3.5 shrink-0 text-zinc-300 transition-transform duration-150 group-hover/row:translate-x-0.5 group-hover/row:text-zinc-600 dark:text-zinc-600 dark:group-hover/row:text-zinc-300"
                          aria-hidden="true"
                        />
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>

            <!-- Mobile Stacked Minimal Alert Cards -->
            <div class="divide-y divide-zinc-100 md:hidden dark:divide-zinc-800/80">
              <button
                v-for="row in summary.alert_items"
                :key="row.id"
                type="button"
                class="flex w-full cursor-pointer flex-col gap-1.5 px-4 py-3.5 text-left transition-colors hover:bg-zinc-50/80 active:bg-zinc-100/60 dark:hover:bg-zinc-800/40 dark:active:bg-zinc-800/70"
                @click="goToAlertItem(row)"
              >
                <div class="flex items-start justify-between gap-2.5">
                  <span class="min-w-0 flex-1 text-sm font-medium text-zinc-950 dark:text-zinc-50">
                    {{ row.medicine?.name }}
                  </span>
                  <UiBadge
                    :variant="getExpiryMeta(row).badgeVariant"
                    size="sm"
                    dot
                    class="num-tabular shrink-0"
                  >
                    {{ getExpiryMeta(row).shortLabel || getExpiryMeta(row).label }}
                  </UiBadge>
                </div>

                <div
                  class="num-tabular flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-xs text-zinc-500 dark:text-zinc-400"
                >
                  <span>{{ row.location || '未填位置' }}</span>
                  <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
                  <span>效期至 {{ row.expiry_date }}</span>
                  <template v-if="row.batch_no">
                    <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
                    <span>批号 {{ row.batch_no }}</span>
                  </template>
                </div>

                <div class="flex items-center justify-between gap-2 pt-0.5 text-xs">
                  <span
                    v-if="row.status === 'EXPIRED'"
                    class="font-medium text-rose-600 dark:text-rose-400"
                  >
                    严禁服用，立即移出清理
                  </span>
                  <span v-else class="font-medium text-amber-600 dark:text-amber-400">
                    即将到期，注意核对性状
                  </span>
                  <span class="shrink-0 text-zinc-400 dark:text-zinc-400">去处理 →</span>
                </div>
              </button>
            </div>
          </template>
        </UiCard>

        <!-- Right (5 cols): Recent Safety Detection Timeline Feed -->
        <UiCard class="flex h-full flex-col lg:col-span-5" padding="md">
          <template #header>
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                最近安全检测动态
              </h2>
              <UiButton
                variant="ghost"
                size="sm"
                class="shrink-0 text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
                @click="router.push('/conflict')"
              >
                检测中心 →
              </UiButton>
            </div>
          </template>

          <UiEmptyState
            v-if="recentLogs.length === 0"
            :icon="ShieldCheck"
            compact
            title="暂无安全检测记录"
            description="选择家庭成员与常备药品，一键排查重成分、配伍冲突与人群禁忌。"
          >
            <template #action>
              <UiButton variant="default" size="sm" @click="router.push('/conflict')">
                立即体验冲突检测
              </UiButton>
            </template>
          </UiEmptyState>

          <ol v-else class="relative space-y-1">
            <li
              v-for="(log, idx) in recentLogs"
              :key="log.id"
              class="relative pl-5"
            >
              <!-- Vertical connecting hairline -->
              <span
                v-if="idx < recentLogs.length - 1"
                class="pointer-events-none absolute top-4 bottom-[-4px] left-[4.5px] w-px bg-zinc-200/80 dark:bg-zinc-800"
                aria-hidden="true"
              />
              <!-- Single semantic dot -->
              <span
                class="pointer-events-none absolute top-[11px] left-0 h-2.5 w-2.5 rounded-full ring-4 ring-white dark:ring-[#111113]"
                :class="logDotClass(log.overall_level)"
                aria-hidden="true"
              />

              <button
                type="button"
                class="block w-full cursor-pointer rounded-lg px-2.5 py-2 text-left transition-colors hover:bg-zinc-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/15 dark:hover:bg-zinc-900/70 dark:focus-visible:ring-zinc-100/20"
                @click="goToSafetyLog(log)"
              >
                <div class="flex items-center justify-between gap-2">
                  <div class="flex min-w-0 items-center gap-2">
                    <span
                      class="truncate text-sm font-medium text-zinc-950 dark:text-zinc-100"
                    >
                      {{ log.member_name || '通用检测' }}
                    </span>
                    <span
                      class="shrink-0 text-[11px] font-medium"
                      :class="logLevelTextClass(log.overall_level)"
                    >
                      {{ logLevelLabel(log.overall_level) }}
                    </span>
                  </div>
                  <time
                    class="num-tabular shrink-0 text-[11px] text-zinc-400 dark:text-zinc-400"
                  >
                    {{ formatTime(log.created_at) }}
                  </time>
                </div>

                <div
                  v-if="(log.checked_medicines || []).length > 0"
                  class="mt-1 truncate text-xs font-medium text-zinc-700 dark:text-zinc-300"
                >
                  {{ (log.checked_medicines || []).join(' + ') }}
                </div>

                <p
                  v-if="log.summary"
                  class="mt-0.5 line-clamp-2 text-xs leading-relaxed text-zinc-500 dark:text-zinc-400"
                >
                  {{ log.summary }}
                </p>
              </button>
            </li>
          </ol>
        </UiCard>
      </div>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import {
  AlertCircle,
  ArrowUpRight,
  Ban,
  CheckCircle2,
  ChevronRight,
  Clock,
  MapPin,
  Package,
  RefreshCw,
  ScanLine,
  ShieldAlert,
  ShieldCheck,
  Stethoscope,
  Users,
} from 'lucide-vue-next'
import { dashboardApi, extractApiError } from '@/api'
import { getExpiryMeta } from '@/lib/expiry'
import {
  UiBadge,
  UiButton,
  UiCard,
  UiEmptyState,
  UiProgressRing,
  UiSkeleton,
} from '@/components/ui'

const router = useRouter()
const failed = ref(false)
const errorMessage = ref('')
const initialLoading = ref(true)
const refreshing = ref(false)
let loadedOnce = false

const summary = reactive({
  total_items: 0,
  normal_count: 0,
  expiring_count: 0,
  expired_count: 0,
  used_up_count: 0,
  member_count: 0,
  high_risk_intercept_count: 0,
  total_catalog_count: 50,
  total_ddi_rules_count: 18,
  expiring_7d_count: 0,
  location_counts: {},
  alert_items: [],
  recent_logs: [],
})

const catalogCount = computed(() => summary.total_catalog_count || 50)
const ddiRulesCount = computed(() => summary.total_ddi_rules_count || 18)
const highRiskCount = computed(() => summary.high_risk_intercept_count ?? 0)
const expiring7dCount = computed(() => summary.expiring_7d_count ?? 0)
const recentLogs = computed(() =>
  Array.isArray(summary.recent_logs) ? summary.recent_logs.slice(0, 5) : [],
)
const locationEntries = computed(() => Object.entries(summary.location_counts || {}))

const activeTotal = computed(
  () => (summary.normal_count || 0) + (summary.expiring_count || 0) + (summary.expired_count || 0),
)

const healthRatios = computed(() => {
  const total = activeTotal.value
  if (total <= 0) {
    return { normal: 0, expiring: 0, expired: 0 }
  }
  const normal = Math.round(((summary.normal_count || 0) / total) * 100)
  const expiring = Math.round(((summary.expiring_count || 0) / total) * 100)
  const expired = Math.max(0, 100 - normal - expiring)
  return { normal, expiring, expired }
})

const healthScore = computed(() => {
  if (activeTotal.value <= 0) return 100
  return healthRatios.value.normal
})

const healthRingTone = computed(() => {
  if (healthScore.value >= 75 && (summary.expired_count || 0) === 0) return 'emerald'
  if (healthScore.value >= 50) return 'amber'
  return 'rose'
})

const healthBadgeVariant = computed(() => {
  if (healthRingTone.value === 'emerald') return 'safe'
  if (healthRingTone.value === 'amber') return 'warning'
  return 'danger'
})

const healthStatusLabel = computed(() => {
  if (healthRingTone.value === 'emerald') return '状态良好'
  if (healthRingTone.value === 'amber') return '建议复核'
  return '需清理过期'
})

const healthAriaLabel = computed(
  () =>
    `药箱效期分布：正常可用 ${summary.normal_count} 盒（${healthRatios.value.normal}%），临期 ${summary.expiring_count} 盒（${healthRatios.value.expiring}%），过期 ${summary.expired_count} 盒（${healthRatios.value.expired}%）`,
)

function goToAlertItem(row) {
  if (!row?.id) {
    router.push('/inventory')
    return
  }
  router.push({
    path: '/inventory',
    query: { highlight: String(row.id) },
  })
}

function goToStatusFilter(status) {
  router.push({
    path: '/inventory',
    query: { status, spotlight: status },
  })
}

function goToLocation(loc) {
  router.push({
    path: '/inventory',
    query: { q: loc, spotlight: 'ALL' },
  })
}

function goToSafetyLog(log) {
  const meds = Array.isArray(log?.checked_medicines) ? log.checked_medicines.filter(Boolean) : []
  if (meds.length === 0) {
    router.push('/conflict')
    return
  }
  const query = { log_meds: meds.join('|') }
  if (log?.member_name && log.member_name !== '未指定成员') {
    query.log_member = log.member_name
  }
  router.push({ path: '/conflict', query })
}

function logDotClass(level) {
  if (level === 'HIGH') return 'bg-rose-500 dark:bg-rose-400'
  if (level === 'MEDIUM') return 'bg-amber-500 dark:bg-amber-400'
  return 'bg-emerald-500 dark:bg-emerald-400'
}

function logLevelTextClass(level) {
  if (level === 'HIGH') return 'text-rose-600 dark:text-rose-400'
  if (level === 'MEDIUM') return 'text-amber-600 dark:text-amber-400'
  return 'text-emerald-600 dark:text-emerald-400'
}

function logLevelLabel(level) {
  if (level === 'HIGH') return '高危拦截'
  if (level === 'MEDIUM') return '中风险'
  return '安全通过'
}

function formatTime(iso) {
  if (!iso) return ''
  const s = String(iso).replace('T', ' ')
  return s.slice(5, 16)
}

async function loadSummary() {
  if (loadedOnce) {
    refreshing.value = true
  } else {
    initialLoading.value = true
  }
  try {
    const data = await dashboardApi.getSummary()
    Object.assign(summary, {
      total_catalog_count: 50,
      total_ddi_rules_count: 18,
      high_risk_intercept_count: 0,
      expiring_7d_count: 0,
      location_counts: {},
      recent_logs: [],
      alert_items: [],
      ...data,
    })
    failed.value = false
    errorMessage.value = ''
    loadedOnce = true
  } catch (err) {
    failed.value = true
    errorMessage.value = extractApiError(
      err,
      '请检查后端服务状态后重试，规则引擎恢复后即可正常展示药箱态势。',
    )
  } finally {
    initialLoading.value = false
    refreshing.value = false
  }
}

onMounted(loadSummary)
</script>
