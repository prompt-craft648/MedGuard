<template>
  <div class="space-y-5">
    <!-- Top Compact Toolbar (No enclosing box — sits cleanly on neutral canvas) -->
    <section class="space-y-3" aria-label="库存筛选与操作栏">
      <!-- Row 1: Search Input + Primary Actions -->
      <div class="flex flex-col gap-2.5 sm:flex-row sm:items-center">
        <UiInput
          v-model="searchText"
          placeholder="搜索药品名、有效成分、分类或批号..."
          clearable
          class="h-10 w-full sm:flex-1"
          aria-label="搜索药箱库存"
          @enter="loadInventory"
          @clear="loadInventory"
        >
          <template #prefix>
            <Search class="h-4 w-4" aria-hidden="true" />
          </template>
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

          <UiButton
            variant="default"
            size="lg"
            class="flex-1 sm:flex-none"
            @click="openAddDialog"
          >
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
            data-compact
            :aria-selected="statusFilter === tab.value"
            :class="
              cn(
                'inline-flex shrink-0 cursor-pointer items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium whitespace-nowrap transition-all duration-150',
                statusFilter === tab.value
                  ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
              )
            "
            @click="selectStatus(tab.value)"
          >
            <span>{{ tab.label }}</span>
            <span
              :class="
                cn(
                  'num-tabular rounded px-1 py-0.5 text-[11px] leading-none',
                  statusFilter === tab.value
                    ? tab.activeCountClass
                    : tab.idleCountClass,
                )
              "
            >
              {{ tab.count }}
            </span>
          </button>
        </div>

        <div class="flex shrink-0 items-center gap-2">
          <span
            v-if="loading && hasLoadedOnce"
            class="hidden items-center gap-1 text-xs text-zinc-400 sm:inline-flex dark:text-zinc-500"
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
              data-compact
              aria-label="卡片视图"
              title="卡片视图"
              :aria-pressed="viewMode === 'card'"
              :class="
                cn(
                  'inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md transition-all duration-150',
                  viewMode === 'card'
                    ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                    : 'text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100',
                )
              "
              @click="setViewMode('card')"
            >
              <LayoutGrid class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
            <button
              type="button"
              data-compact
              aria-label="表格视图"
              title="表格视图"
              :aria-pressed="viewMode === 'table'"
              :class="
                cn(
                  'inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-md transition-all duration-150',
                  viewMode === 'table'
                    ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                    : 'text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100',
                )
              "
              @click="setViewMode('table')"
            >
              <List class="h-3.5 w-3.5" aria-hidden="true" />
            </button>
          </div>
        </div>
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
        <div class="flex gap-3">
          <UiSkeleton class="h-3.5 w-20" />
          <UiSkeleton class="h-3.5 w-24" />
        </div>
        <div class="flex gap-1.5">
          <UiSkeleton class="h-5 w-24" />
          <UiSkeleton class="h-5 w-20" />
        </div>
        <div class="space-y-1.5">
          <UiSkeleton class="h-3 w-full" />
          <UiSkeleton class="h-1 w-full" rounded="full" />
        </div>
        <div class="flex items-center justify-between border-t border-zinc-100 pt-3.5 dark:border-zinc-800">
          <UiSkeleton class="h-5 w-16" />
          <div class="flex gap-2">
            <UiSkeleton class="h-8 w-20" rounded="lg" />
            <UiSkeleton class="h-8 w-8" rounded="lg" />
          </div>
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
          <UiButton v-if="hasActiveFilters" variant="outline" size="sm" @click="resetFilters">
            清空筛选条件
          </UiButton>
          <UiButton variant="default" size="sm" @click="openAddDialog">
            <Plus class="h-4 w-4" />
            <span>扫码 / 入库</span>
          </UiButton>
        </template>
      </UiEmptyState>
    </UiCard>

    <!-- Card View (Homebox / Shelf.nu Inspired Pure White Minimalist Cards) -->
    <section
      v-else-if="viewMode === 'card'"
      class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3"
      aria-label="药品库存卡片列表"
    >
      <article
        v-for="row in items"
        :key="row.id"
        :class="
          cn(
            'group flex flex-col gap-3.5 rounded-xl border border-zinc-200/80 bg-white p-5 shadow-[0_1px_2px_rgba(0,0,0,0.025)] transition-colors duration-150 hover:border-zinc-300 dark:border-zinc-800 dark:bg-[#111113] dark:shadow-none dark:hover:border-zinc-700',
            row.status === 'USED_UP' && 'opacity-75',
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

          <UiBadge :variant="expiryMeta(row).variant" dot size="sm" class="shrink-0">
            {{ expiryMeta(row).label }}
          </UiBadge>
        </div>

        <!-- Quiet 2-Item Meta Row: Location + Batch -->
        <div class="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-zinc-500 dark:text-zinc-400">
          <span class="inline-flex min-w-0 items-center gap-1.5">
            <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-500" aria-hidden="true" />
            <span class="truncate">{{ row.location || '未填位置' }}</span>
          </span>
          <span class="num-tabular inline-flex min-w-0 items-center gap-1.5">
            <Hash class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-500" aria-hidden="true" />
            <span class="truncate">{{ row.batch_no ? `批号 ${row.batch_no}` : '未登记批号' }}</span>
          </span>
        </div>

        <!-- Subtle Monochrome Ingredient Pills (Up to 4 + +N Overflow) -->
        <div
          v-if="row.medicine.ingredients && row.medicine.ingredients.length"
          class="flex flex-wrap items-center gap-1.5"
        >
          <span
            v-for="ing in row.medicine.ingredients.slice(0, 4)"
            :key="ing.id"
            class="inline-flex max-w-full items-center truncate rounded-md bg-zinc-100 px-2 py-0.5 text-[11px] font-medium text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
          >
            {{ formatIngredientPill(ing) }}
          </span>
          <span
            v-if="row.medicine.ingredients.length > 4"
            :title="formatOverflowIngredients(row.medicine.ingredients.slice(4))"
            class="num-tabular inline-flex items-center rounded-md bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
          >
            +{{ row.medicine.ingredients.length - 4 }}
          </span>
        </div>

        <!-- Slim 4px Expiry Health Line (Date Only — Zero Duplicate Status Label) -->
        <div class="space-y-1.5 pt-0.5">
          <div class="flex items-center justify-between text-xs">
            <span class="inline-flex items-center gap-1.5 text-zinc-500 dark:text-zinc-400">
              <Calendar class="h-3.5 w-3.5 shrink-0 text-zinc-400 dark:text-zinc-500" aria-hidden="true" />
              <span>有效期至</span>
            </span>
            <span class="num-tabular font-medium text-zinc-700 dark:text-zinc-300">
              {{ row.expiry_date }}
            </span>
          </div>
          <div
            class="h-1 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800"
            role="progressbar"
            :aria-valuenow="expiryMeta(row).pct"
            aria-valuemin="0"
            aria-valuemax="100"
            :aria-label="`效期进度 ${expiryMeta(row).pct}%`"
          >
            <div
              :class="cn('h-full rounded-full transition-all duration-300', expiryMeta(row).barClass)"
              :style="{ width: `${expiryMeta(row).pct}%` }"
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
                    ? 'text-zinc-400 dark:text-zinc-500'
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
              @click="consumeOne(row)"
            >
              服药 -1
            </UiButton>

            <UiButton
              variant="ghost"
              size="icon"
              class="h-8 w-8 text-zinc-500 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
              aria-label="编辑药品信息"
              title="编辑"
              :disabled="clearingExpired"
              @click="openEditDialog(row)"
            >
              <Pencil class="h-3.5 w-3.5" aria-hidden="true" />
            </UiButton>

            <UiButton
              variant="ghost"
              size="icon"
              class="h-8 w-8 text-zinc-400 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-500 dark:hover:bg-rose-950/50 dark:hover:text-rose-400"
              aria-label="删除库存记录"
              title="删除"
              :disabled="clearingExpired"
              @click="openDeleteDialog(row)"
            >
              <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
            </UiButton>
          </div>
        </div>
      </article>
    </section>

    <!-- Desktop Hairline Table Mode -->
    <UiCard v-else padding="none" class="overflow-hidden">
      <div class="overflow-x-auto">
        <table class="w-full min-w-[760px] border-collapse text-left text-sm">
          <thead>
            <tr
              class="border-b border-zinc-200/80 bg-zinc-50/70 text-xs font-medium text-zinc-500 dark:border-zinc-800 dark:bg-zinc-900/50 dark:text-zinc-400"
            >
              <th scope="col" class="px-5 py-3 font-medium">药品与成分</th>
              <th scope="col" class="w-36 px-4 py-3 font-medium">存放位置</th>
              <th scope="col" class="w-36 px-4 py-3 font-medium">余量</th>
              <th scope="col" class="w-48 px-4 py-3 font-medium">效期状态</th>
              <th scope="col" class="w-44 px-5 py-3 text-right font-medium">操作</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-zinc-100 dark:divide-zinc-800/80">
            <tr
              v-for="row in items"
              :key="row.id"
              :class="
                cn(
                  'transition-colors hover:bg-zinc-50/80 dark:hover:bg-zinc-900/40',
                  row.status === 'USED_UP' && 'opacity-70',
                )
              "
            >
              <!-- Medicine & Ingredients -->
              <td class="px-5 py-3.5 align-top">
                <div class="font-semibold text-zinc-950 dark:text-zinc-50">
                  {{ row.medicine.name }}
                </div>
                <div class="mt-0.5 text-xs text-zinc-500 dark:text-zinc-400">
                  {{ row.medicine.specification }}
                  <span v-if="row.medicine.approval_number"> · {{ row.medicine.approval_number }}</span>
                </div>
                <div
                  v-if="row.medicine.ingredients && row.medicine.ingredients.length"
                  class="mt-2 flex flex-wrap items-center gap-1"
                >
                  <span
                    v-for="ing in row.medicine.ingredients.slice(0, 3)"
                    :key="ing.id"
                    class="inline-flex items-center rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-700 dark:bg-zinc-800 dark:text-zinc-300"
                  >
                    {{ formatIngredientPill(ing) }}
                  </span>
                  <span
                    v-if="row.medicine.ingredients.length > 3"
                    :title="formatOverflowIngredients(row.medicine.ingredients.slice(3))"
                    class="num-tabular inline-flex items-center rounded bg-zinc-100 px-1.5 py-0.5 text-[11px] font-medium text-zinc-500 dark:bg-zinc-800 dark:text-zinc-400"
                  >
                    +{{ row.medicine.ingredients.length - 3 }}
                  </span>
                </div>
              </td>

              <!-- Location & Batch -->
              <td class="px-4 py-3.5 align-top">
                <div class="inline-flex items-center gap-1.5 text-sm text-zinc-700 dark:text-zinc-300">
                  <MapPin class="h-3.5 w-3.5 shrink-0 text-zinc-400" aria-hidden="true" />
                  <span>{{ row.location || '未填位置' }}</span>
                </div>
                <div
                  v-if="row.batch_no"
                  class="num-tabular mt-1 text-xs text-zinc-400 dark:text-zinc-500"
                >
                  批号 {{ row.batch_no }}
                </div>
              </td>

              <!-- Quantity Stepper -->
              <td class="px-4 py-3.5 align-top">
                <div class="inline-flex items-center gap-1.5">
                  <div
                    class="inline-flex items-center rounded-lg border border-zinc-200/90 bg-white dark:border-zinc-800 dark:bg-zinc-900"
                  >
                    <button
                      type="button"
                      data-compact
                      aria-label="减少库存数量"
                      :disabled="row.quantity <= 0 || clearingExpired || !!updatingQtyIds[row.id] || !!consumingIds[row.id]"
                      class="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-l-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900 disabled:pointer-events-none disabled:opacity-40 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
                      @click="updateQty(row, Math.max(0, row.quantity - 1))"
                    >
                      <Minus class="h-3 w-3" aria-hidden="true" />
                    </button>
                    <span
                      class="num-tabular min-w-[2rem] text-center text-xs font-semibold text-zinc-900 dark:text-zinc-100"
                    >
                      {{ row.quantity }}
                    </span>
                    <button
                      type="button"
                      data-compact
                      aria-label="增加库存数量"
                      :disabled="row.quantity >= 99 || clearingExpired || !!updatingQtyIds[row.id] || !!consumingIds[row.id]"
                      class="inline-flex h-7 w-7 cursor-pointer items-center justify-center rounded-r-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900 disabled:pointer-events-none disabled:opacity-40 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
                      @click="updateQty(row, Math.min(99, row.quantity + 1))"
                    >
                      <Plus class="h-3 w-3" aria-hidden="true" />
                    </button>
                  </div>
                  <span class="text-xs text-zinc-500 dark:text-zinc-400">{{ row.unit || '盒' }}</span>
                </div>
              </td>

              <!-- Expiry Status + Date + 4px Bar -->
              <td class="px-4 py-3.5 align-top">
                <div class="space-y-1.5">
                  <div class="flex items-center justify-between gap-2">
                    <UiBadge :variant="expiryMeta(row).variant" dot size="sm">
                      {{ expiryMeta(row).label }}
                    </UiBadge>
                  </div>
                  <div class="num-tabular text-xs text-zinc-500 dark:text-zinc-400">
                    有效期至 {{ row.expiry_date }}
                  </div>
                  <div class="h-1 w-full overflow-hidden rounded-full bg-zinc-100 dark:bg-zinc-800">
                    <div
                      :class="cn('h-full rounded-full transition-all duration-300', expiryMeta(row).barClass)"
                      :style="{ width: `${expiryMeta(row).pct}%` }"
                    />
                  </div>
                </div>
              </td>

              <!-- Actions -->
              <td class="px-5 py-3.5 text-right align-top">
                <div class="inline-flex items-center justify-end gap-1">
                  <UiButton
                    variant="outline"
                    size="sm"
                    :disabled="isConsumeDisabled(row)"
                    :loading="!!consumingIds[row.id]"
                    :title="consumeDisabledReason(row)"
                    @click="consumeOne(row)"
                  >
                    服药 -1
                  </UiButton>
                  <UiButton
                    variant="ghost"
                    size="icon"
                    class="h-8 w-8 text-zinc-500 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
                    aria-label="编辑药品信息"
                    title="编辑"
                    :disabled="clearingExpired"
                    @click="openEditDialog(row)"
                  >
                    <Pencil class="h-3.5 w-3.5" aria-hidden="true" />
                  </UiButton>
                  <UiButton
                    variant="ghost"
                    size="icon"
                    class="h-8 w-8 text-zinc-400 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-500 dark:hover:bg-rose-950/50 dark:hover:text-rose-400"
                    aria-label="删除库存记录"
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
        <div
          v-for="item in expiredItems"
          :key="item.id"
          class="flex items-start justify-between gap-3 px-3 py-2.5 text-xs"
        >
          <div class="min-w-0 flex-1">
            <div class="truncate font-medium text-zinc-900 dark:text-zinc-100">
              {{ item.medicine.name }}
            </div>
            <div class="mt-0.5 flex flex-wrap items-center gap-x-2.5 gap-y-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">
              <span class="inline-flex items-center gap-1">
                <MapPin class="h-3 w-3 shrink-0" aria-hidden="true" />
                {{ item.location || '未填位置' }}
              </span>
              <span v-if="item.batch_no" class="num-tabular">批号 {{ item.batch_no }}</span>
            </div>
          </div>
          <div class="shrink-0 text-right">
            <div class="num-tabular font-medium text-rose-600 dark:text-rose-400">
              {{ item.expiry_date }}
            </div>
            <div class="num-tabular text-[11px] text-zinc-400 dark:text-zinc-500">
              过期 {{ Math.abs(item.days_left) }} 天
            </div>
          </div>
        </div>
      </div>
    </UiConfirmDialog>

    <!-- Single-Item Delete Confirm Dialog -->
    <UiConfirmDialog
      v-model:open="deleteDialogOpen"
      title="删除库存记录"
      :description="
        deleteTarget
          ? `确认从药箱中移除「${deleteTarget.medicine.name}」吗？此操作无法撤销。`
          : '确认删除该库存记录吗？'
      "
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
    <UiDialog
      v-model:open="dialogOpen"
      :title="editingItem ? '编辑库存药品' : '药品入库'"
      :description="
        editingItem
          ? `更新「${editingItem.medicine.name}」的效期、余量、存放位置或批号`
          : '支持手动选择标准药品、69 条码扫描识别或拍照 OCR 自动提取草稿'
      "
      max-width="640px"
      :closable="!intakeBusy"
      @close="handleDialogClosed"
    >
      <div class="space-y-5">
        <!-- 3-Segment Add Mode Switcher (Add Mode Only) -->
        <div
          v-if="!editingItem"
          role="tablist"
          aria-label="选择入库方式"
          class="grid grid-cols-3 gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/85 p-1 dark:border-zinc-800 dark:bg-zinc-900"
        >
          <button
            v-for="mode in ADD_MODES"
            :key="mode.key"
            type="button"
            role="tab"
            data-compact
            :aria-selected="addMode === mode.key"
            :disabled="intakeBusy"
            :class="
              cn(
                'inline-flex cursor-pointer items-center justify-center gap-1.5 rounded-lg px-2.5 py-2 text-xs font-medium transition-all duration-150 disabled:pointer-events-none disabled:opacity-50 sm:text-sm',
                addMode === mode.key
                  ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
                  : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
              )
            "
            @click="addMode = mode.key"
          >
            <component :is="mode.icon" class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span class="truncate">{{ mode.label }}</span>
          </button>
        </div>

        <!-- Mode Panel 1: Barcode Scanning -->
        <section
          v-if="!editingItem && addMode === 'barcode'"
          class="space-y-3.5 rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-4 dark:border-zinc-800 dark:bg-zinc-900/40"
          aria-label="条码扫码识别"
        >
          <!-- Manual / Scanner Input -->
          <div class="space-y-1.5">
            <label
              for="barcode-input"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              药品条形码
            </label>
            <div class="flex items-center gap-2">
              <UiInput
                id="barcode-input"
                v-model="barcodeInput"
                placeholder="输入或扫描 69 开头条形码..."
                clearable
                :disabled="intakeBusy"
                class="flex-1"
                @enter="handleBarcodeScan"
              >
                <template #prefix>
                  <ScanBarcode class="h-4 w-4" aria-hidden="true" />
                </template>
              </UiInput>
              <UiButton
                variant="default"
                size="md"
                :loading="recognizing"
                :disabled="submitting"
                @click="handleBarcodeScan"
              >
                查条码
              </UiButton>
            </div>
          </div>

          <!-- Demo Quick-Fill Barcode Chips -->
          <div class="flex flex-wrap items-center gap-1.5">
            <span class="mr-0.5 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
              演示快捷条码:
            </span>
            <button
              v-for="demo in DEMO_BARCODES"
              :key="demo.code"
              type="button"
              data-compact
              :disabled="intakeBusy"
              class="inline-flex cursor-pointer items-center rounded-md border border-zinc-200/90 bg-white px-2 py-1 text-xs font-medium text-zinc-700 transition-colors hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-950 disabled:pointer-events-none disabled:opacity-50 dark:border-zinc-700/80 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:border-zinc-600 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
              @click="quickScan(demo.code)"
            >
              {{ demo.label }}
            </button>
          </div>

          <!-- Live Camera & Image Decode Controls -->
          <div class="space-y-2.5 border-t border-zinc-200/70 pt-3 dark:border-zinc-800">
            <div class="flex flex-wrap items-center gap-2">
              <UiButton
                v-if="!scannerActive"
                variant="outline"
                size="sm"
                :loading="scannerStarting"
                :disabled="intakeBusy || barcodeDecoding"
                @click="startScanner"
              >
                <Camera class="h-3.5 w-3.5" aria-hidden="true" />
                <span>开启摄像头扫码</span>
              </UiButton>

              <template v-else>
                <UiButton
                  variant="default"
                  size="sm"
                  :loading="barcodeDecoding"
                  @click="handleCaptureAndDecode"
                >
                  <ScanLine class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>截图强力识别</span>
                </UiButton>
                <UiButton
                  variant="outline"
                  size="sm"
                  @click="stopScanner"
                >
                  <VideoOff class="h-3.5 w-3.5" aria-hidden="true" />
                  <span>关闭摄像头</span>
                </UiButton>
              </template>

              <UiButton
                variant="subtle"
                size="sm"
                :loading="barcodeDecoding"
                :disabled="intakeBusy"
                @click="triggerBarcodeFileUpload"
              >
                <Upload class="h-3.5 w-3.5" aria-hidden="true" />
                <span>上传条码照片识别</span>
              </UiButton>

              <input
                ref="barcodeFileInputRef"
                type="file"
                accept="image/*"
                class="hidden"
                @change="handleBarcodeFileChange"
              />

              <select
                v-if="availableCameras.length > 1"
                v-model="selectedCameraId"
                :disabled="scannerActive"
                aria-label="选择摄像头设备"
                class="h-8 max-w-[200px] rounded-lg border border-zinc-200 bg-white px-2.5 text-xs text-zinc-700 focus:border-zinc-400 focus:outline-none disabled:opacity-55 dark:border-zinc-700 dark:bg-zinc-900 dark:text-zinc-200"
              >
                <option
                  v-for="cam in availableCameras"
                  :key="cam.id"
                  :value="cam.id"
                >
                  {{ cam.label || `摄像头 ${cam.id.slice(0, 6)}` }}
                </option>
              </select>
            </div>

            <!-- Camera Error Alert -->
            <div
              v-if="cameraError"
              role="alert"
              class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
            >
              <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
              <span class="leading-relaxed">{{ cameraError }}</span>
            </div>

            <!-- Live Barcode Reader Viewport -->
            <div
              v-show="scannerActive"
              class="overflow-hidden rounded-xl border border-zinc-200 bg-zinc-950/95 p-2 dark:border-zinc-800"
            >
              <div id="medbox-barcode-reader" class="barcode-reader min-h-[210px] w-full overflow-hidden rounded-lg" />
              <p class="mt-2 px-1 text-center text-[11px] leading-relaxed text-zinc-300">
                正在实时扫描<span v-if="scannerResolution" class="num-tabular">（{{ scannerResolution }}）</span>…
                建议药盒距镜头 20～30cm、条码水平且光线充足；若对焦模糊可点「截图强力识别」或「上传条码照片识别」
              </p>
            </div>
          </div>

          <!-- Barcode Match Preview / Inline Feedback -->
          <div
            v-if="barcodeMatchedMed"
            class="flex items-start gap-2.5 rounded-lg border border-emerald-200/80 bg-emerald-50/70 px-3 py-2.5 text-xs dark:border-emerald-900/60 dark:bg-emerald-950/40"
          >
            <CheckCircle2 class="mt-0.5 h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
            <div class="min-w-0 flex-1">
              <div class="font-semibold text-emerald-900 dark:text-emerald-200">
                已匹配：{{ barcodeMatchedMed.name }}
                <span class="font-normal text-emerald-700 dark:text-emerald-300">
                  （{{ barcodeMatchedMed.specification }}）
                </span>
              </div>
              <div
                v-if="barcodeMatchedMed.ingredients?.length"
                class="mt-0.5 truncate text-[11px] text-emerald-800/80 dark:text-emerald-300/80"
              >
                有效成分：{{ formatIngredientsLine(barcodeMatchedMed) }}
              </div>
            </div>
          </div>
          <div
            v-else-if="barcodeFeedback"
            class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50/80 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
          >
            <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span>{{ barcodeFeedback }}</span>
          </div>
        </section>

        <!-- Mode Panel 2: OCR Photo Recognition -->
        <section
          v-if="!editingItem && addMode === 'ocr'"
          class="space-y-3.5 rounded-xl border border-zinc-200/80 bg-zinc-50/60 p-4 dark:border-zinc-800 dark:bg-zinc-900/40"
          aria-label="OCR 拍照识别"
        >
          <p class="text-xs leading-relaxed text-zinc-500 dark:text-zinc-400">
            支持开启后置摄像头直接拍摄药盒，或从相册上传照片，并可补充关键词提示辅助提取药品与有效期草稿。
          </p>

          <!-- Camera & Upload Controls -->
          <div class="flex flex-wrap items-center gap-2">
            <UiButton
              v-if="!ocrCameraActive"
              variant="outline"
              size="sm"
              :disabled="intakeBusy"
              @click="startCamera"
            >
              <Camera class="h-3.5 w-3.5" aria-hidden="true" />
              <span>开启拍照识别</span>
            </UiButton>
            <template v-else>
              <UiButton variant="default" size="sm" @click="handleCaptureOcrPhoto">
                <Camera class="h-3.5 w-3.5" aria-hidden="true" />
                <span>拍照截取</span>
              </UiButton>
              <UiButton variant="outline" size="sm" @click="stopCamera">
                <VideoOff class="h-3.5 w-3.5" aria-hidden="true" />
                <span>关闭摄像头</span>
              </UiButton>
            </template>

            <UiButton
              variant="subtle"
              size="sm"
              :disabled="intakeBusy"
              @click="triggerOcrFileUpload"
            >
              <ImagePlus class="h-3.5 w-3.5" aria-hidden="true" />
              <span>上传药盒照片</span>
            </UiButton>

            <input
              ref="ocrFileInputRef"
              type="file"
              accept="image/*"
              capture="environment"
              class="hidden"
              @change="onOcrFileChange"
            />
          </div>

          <!-- OCR Camera Error -->
          <div
            v-if="ocrCameraError"
            role="alert"
            class="flex items-start gap-2 rounded-lg border border-amber-200/80 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
          >
            <AlertTriangle class="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            <span class="leading-relaxed">{{ ocrCameraError }}</span>
          </div>

          <!-- Live Rear Camera Preview -->
          <div
            v-show="ocrCameraActive"
            class="overflow-hidden rounded-xl border border-zinc-200 bg-black dark:border-zinc-800"
          >
            <video
              ref="videoRef"
              class="max-h-60 w-full object-cover"
              autoplay
              playsinline
              muted
            />
          </div>
          <canvas ref="canvasRef" class="hidden" />

          <!-- Captured / Uploaded Photo Preview -->
          <div
            v-if="previewUrl"
            class="flex items-center gap-3 rounded-lg border border-zinc-200/80 bg-white p-2.5 dark:border-zinc-800 dark:bg-[#111113]"
          >
            <img
              :src="previewUrl"
              alt="药盒照片预览"
              class="h-14 w-20 shrink-0 rounded-md border border-zinc-200/80 object-cover dark:border-zinc-700"
            />
            <div class="min-w-0 flex-1">
              <div class="truncate text-xs font-medium text-zinc-900 dark:text-zinc-100">
                {{ capturedFile?.name || 'camera_medbox_capture.jpg' }}
              </div>
              <div class="mt-0.5 text-[11px] text-zinc-500 dark:text-zinc-400">
                已就绪，点击「开始 OCR 解析」自动填充下方表单
              </div>
            </div>
            <button
              type="button"
              data-compact
              aria-label="移除照片"
              class="inline-flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-md text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
              @click="clearCapture"
            >
              <X class="h-3.5 w-3.5" />
            </button>
          </div>

          <!-- Optional Hint Text + Extract CTA -->
          <div class="space-y-1.5">
            <label
              for="ocr-hint-input"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              补充关键词提示（选填）
            </label>
            <div class="flex flex-col gap-2 sm:flex-row sm:items-center">
              <UiInput
                id="ocr-hint-input"
                v-model="ocrHint"
                placeholder="例如：布洛芬缓释胶囊 2027-08-15"
                clearable
                :disabled="intakeBusy"
                class="flex-1"
                @enter="handleOcr"
              />
              <UiButton
                variant="default"
                size="md"
                :loading="recognizing"
                :disabled="submitting"
                class="shrink-0"
                @click="handleOcr"
              >
                <Sparkles class="h-3.5 w-3.5" aria-hidden="true" />
                <span>开始 OCR 解析</span>
              </UiButton>
            </div>
          </div>
        </section>

        <!-- Manual Confirmation Banner after Barcode / OCR Draft -->
        <div
          v-if="!editingItem && (needsManualConfirm || ocrNote)"
          class="flex items-start gap-2.5 rounded-xl border border-amber-200/80 bg-amber-50/80 px-3.5 py-2.5 text-xs text-amber-900 dark:border-amber-900/60 dark:bg-amber-950/40 dark:text-amber-200"
        >
          <AlertTriangle class="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" aria-hidden="true" />
          <div class="min-w-0 flex-1 space-y-0.5">
            <div class="font-semibold">待人工核对</div>
            <p class="leading-relaxed text-amber-800/90 dark:text-amber-200/90">
              {{ ocrNote || '已自动回填识别草稿，请对照实际药盒核对药品名称与有效期后再确认入库。' }}
            </p>
          </div>
        </div>

        <!-- Shared Add / Edit Form -->
        <form class="space-y-4" @submit.prevent="submitInventory">
          <!-- Field 1: Medicine Selector (Searchable in Add Mode, Read-Only Summary in Edit Mode) -->
          <div class="space-y-1.5">
            <label class="flex items-center justify-between text-xs font-medium text-zinc-700 dark:text-zinc-300">
              <span>
                标准药品
                <span v-if="!editingItem" class="text-rose-500">*</span>
              </span>
              <span v-if="!editingItem" class="num-tabular text-[11px] font-normal text-zinc-400 dark:text-zinc-500">
                共 {{ catalog.length }} 种标准药品
              </span>
            </label>

            <!-- Edit Mode Read-Only Medicine Summary -->
            <div
              v-if="editingItem"
              class="rounded-xl border border-zinc-200/80 bg-zinc-50/70 px-3.5 py-2.5 dark:border-zinc-800 dark:bg-zinc-900/50"
            >
              <div class="flex items-center gap-2">
                <Pill class="h-4 w-4 shrink-0 text-zinc-500" aria-hidden="true" />
                <span class="text-sm font-semibold text-zinc-950 dark:text-zinc-50">
                  {{ editingItem.medicine.name }}
                </span>
                <span class="text-xs text-zinc-500 dark:text-zinc-400">
                  {{ editingItem.medicine.specification }}
                </span>
              </div>
              <div
                v-if="editingItem.medicine.ingredients?.length"
                class="mt-1 truncate text-xs text-zinc-500 dark:text-zinc-400"
              >
                有效成分：{{ formatIngredientsLine(editingItem.medicine) }}
              </div>
            </div>

            <!-- Add Mode: Searchable Combobox Selector -->
            <div v-else ref="medComboboxRef" class="space-y-1.5">
              <div class="relative">
                <UiInput
                  v-model="medSearchQuery"
                  :placeholder="selectedMedicine ? `${selectedMedicine.name}（${selectedMedicine.specification}）` : '搜索药名、通用名、成分或条码...'"
                  :disabled="submitting"
                  @focus="openMedDropdown"
                  @keydown="handleMedKeydown"
                >
                  <template #prefix>
                    <Search class="h-3.5 w-3.5" aria-hidden="true" />
                  </template>
                  <template #suffix>
                    <button
                      v-if="form.medicine_id && !medSearchQuery"
                      type="button"
                      data-compact
                      aria-label="重新选择药品"
                      class="mr-0.5 inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:bg-zinc-100 hover:text-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
                      @click="clearSelectedMedicine"
                    >
                      <X class="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      data-compact
                      aria-label="展开或收起药品列表"
                      class="inline-flex h-6 w-6 cursor-pointer items-center justify-center rounded text-zinc-400 hover:text-zinc-700 dark:hover:text-zinc-200"
                      @click="toggleMedDropdown"
                    >
                      <ChevronDown
                        :class="cn('h-3.5 w-3.5 transition-transform duration-150', medDropdownOpen && 'rotate-180')"
                      />
                    </button>
                  </template>
                </UiInput>
              </div>

              <!-- Selected Medicine Chip Preview when Dropdown Closed -->
              <div
                v-if="selectedMedicine && !medDropdownOpen"
                class="flex items-center justify-between gap-2 rounded-lg border border-zinc-200/80 bg-zinc-50/70 px-3 py-2 text-xs dark:border-zinc-800 dark:bg-zinc-900/50"
              >
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1.5 font-medium text-zinc-900 dark:text-zinc-100">
                    <Check class="h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" aria-hidden="true" />
                    <span class="truncate">{{ selectedMedicine.name }}</span>
                    <span class="shrink-0 font-normal text-zinc-500 dark:text-zinc-400">
                      {{ selectedMedicine.specification }}
                    </span>
                  </div>
                  <div
                    v-if="selectedMedicine.ingredients?.length"
                    class="mt-0.5 truncate pl-5 text-[11px] text-zinc-500 dark:text-zinc-400"
                  >
                    {{ formatIngredientsLine(selectedMedicine) }}
                  </div>
                </div>
                <button
                  type="button"
                  data-compact
                  class="shrink-0 cursor-pointer text-[11px] font-medium text-zinc-500 hover:text-zinc-900 dark:text-zinc-400 dark:hover:text-zinc-100"
                  @click="openMedDropdown"
                >
                  更换
                </button>
              </div>

              <!-- Inline Collapsible Searchable Dropdown Listbox (Never Clipped by Modal Overflow) -->
              <div
                v-if="medDropdownOpen"
                role="listbox"
                aria-label="标准药品候选列表"
                class="max-h-56 overflow-y-auto overscroll-contain rounded-xl border border-zinc-200 bg-white p-1.5 shadow-lg dark:border-zinc-800 dark:bg-[#111113]"
              >
                <div
                  v-if="filteredCatalog.length === 0"
                  class="py-6 text-center text-xs text-zinc-500 dark:text-zinc-400"
                >
                  未找到包含「{{ medSearchQuery }}」的标准药品
                </div>
                <button
                  v-for="(med, idx) in filteredCatalog"
                  :key="med.id"
                  type="button"
                  role="option"
                  data-compact
                  :aria-selected="form.medicine_id === med.id"
                  :class="
                    cn(
                      'flex w-full cursor-pointer items-start justify-between gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors',
                      idx === medHighlightIdx
                        ? 'bg-zinc-100 dark:bg-zinc-800'
                        : 'hover:bg-zinc-50 dark:hover:bg-zinc-900/70',
                    )
                  "
                  @mouseenter="medHighlightIdx = idx"
                  @click="selectMedicine(med)"
                >
                  <div class="min-w-0 flex-1">
                    <div class="flex items-center gap-2">
                      <span class="truncate text-sm font-medium text-zinc-900 dark:text-zinc-100">
                        {{ med.name }}
                      </span>
                      <span class="shrink-0 text-[11px] text-zinc-400 dark:text-zinc-500">
                        {{ med.specification }}
                      </span>
                    </div>
                    <div
                      v-if="med.ingredients?.length"
                      class="mt-0.5 truncate text-xs text-zinc-500 dark:text-zinc-400"
                    >
                      {{ formatIngredientsLine(med) }}
                    </div>
                  </div>
                  <Check
                    v-if="form.medicine_id === med.id"
                    class="mt-1 h-4 w-4 shrink-0 text-zinc-900 dark:text-zinc-100"
                    aria-hidden="true"
                  />
                </button>
              </div>
            </div>
          </div>

          <!-- Field 2 & 3: Expiry Date + Quantity Stepper / Unit -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div class="space-y-1.5">
              <label
                for="inv-expiry-date"
                class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                有效期至 <span class="text-rose-500">*</span>
              </label>
              <UiInput
                id="inv-expiry-date"
                v-model="form.expiry_date"
                type="date"
                :disabled="submitting"
                class="num-tabular"
              />
            </div>

            <div class="space-y-1.5">
              <label
                for="inv-quantity"
                class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
              >
                库存数量与单位
              </label>
              <div class="flex items-center gap-2">
                <div class="inline-flex items-center gap-1">
                  <UiButton
                    variant="outline"
                    size="icon"
                    class="h-9 w-9"
                    aria-label="减少数量"
                    :disabled="submitting || form.quantity <= minQuantity"
                    @click="stepFormQuantity(-1)"
                  >
                    <Minus class="h-3.5 w-3.5" aria-hidden="true" />
                  </UiButton>
                  <input
                    id="inv-quantity"
                    v-model.number="form.quantity"
                    type="number"
                    :min="minQuantity"
                    max="99"
                    :disabled="submitting"
                    class="num-tabular h-9 w-16 rounded-lg border border-zinc-200 bg-white text-center text-sm font-semibold text-zinc-950 focus:border-zinc-400 focus:ring-2 focus:ring-zinc-900/10 focus:outline-none disabled:opacity-55 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:focus:border-zinc-600"
                    @blur="clampFormQuantity"
                  />
                  <UiButton
                    variant="outline"
                    size="icon"
                    class="h-9 w-9"
                    aria-label="增加数量"
                    :disabled="submitting || form.quantity >= 99"
                    @click="stepFormQuantity(1)"
                  >
                    <Plus class="h-3.5 w-3.5" aria-hidden="true" />
                  </UiButton>
                </div>

                <div class="flex items-center gap-1">
                  <button
                    v-for="u in UNIT_PRESETS"
                    :key="u"
                    type="button"
                    data-compact
                    :disabled="submitting"
                    :class="
                      cn(
                        'h-8 cursor-pointer rounded-md border px-2 text-xs font-medium transition-colors',
                        form.unit === u
                          ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                          : 'border-zinc-200 bg-white text-zinc-600 hover:bg-zinc-50 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-400 dark:hover:bg-zinc-900',
                      )
                    "
                    @click="form.unit = u"
                  >
                    {{ u }}
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Field 4: Location (Quick Preset Pills + Custom Input) -->
          <div class="space-y-2">
            <label
              for="inv-location"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              存放位置
            </label>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="preset in LOCATION_PRESETS"
                :key="preset"
                type="button"
                data-compact
                :disabled="submitting"
                :class="
                  cn(
                    'cursor-pointer rounded-md border px-2.5 py-1 text-xs font-medium transition-colors',
                    form.location === preset
                      ? 'border-zinc-900 bg-zinc-900 text-white dark:border-zinc-100 dark:bg-zinc-100 dark:text-zinc-900'
                      : 'border-zinc-200/90 bg-zinc-50 text-zinc-600 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-900 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-400 dark:hover:border-zinc-700 dark:hover:text-zinc-100',
                  )
                "
                @click="form.location = preset"
              >
                {{ preset }}
              </button>
            </div>
            <UiInput
              id="inv-location"
              v-model="form.location"
              placeholder="输入或选择存放位置，如客厅药箱、冰箱冷藏层"
              clearable
              :disabled="submitting"
            >
              <template #prefix>
                <MapPin class="h-3.5 w-3.5" aria-hidden="true" />
              </template>
            </UiInput>
          </div>

          <!-- Field 5: Batch Number -->
          <div class="space-y-1.5">
            <label
              for="inv-batch-no"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              生产批号（选填）
            </label>
            <UiInput
              id="inv-batch-no"
              v-model="form.batch_no"
              placeholder="如 B202612"
              clearable
              :disabled="submitting"
              class="num-tabular"
            >
              <template #prefix>
                <Hash class="h-3.5 w-3.5" aria-hidden="true" />
              </template>
            </UiInput>
          </div>
        </form>
      </div>

      <template #footer>
        <UiButton
          variant="outline"
          size="md"
          :disabled="intakeBusy"
          @click="dialogOpen = false"
        >
          取消
        </UiButton>
        <UiButton
          variant="default"
          size="md"
          :disabled="recognizing"
          :loading="submitting"
          @click="submitInventory"
        >
          {{ editingItem ? '保存修改' : '确认入库' }}
        </UiButton>
      </template>
    </UiDialog>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  AlertTriangle,
  Calendar,
  Camera,
  Check,
  CheckCircle2,
  ChevronDown,
  FileEdit,
  Hash,
  ImagePlus,
  LayoutGrid,
  List,
  Loader2,
  MapPin,
  Minus,
  Package,
  Pencil,
  Pill,
  Plus,
  RefreshCw,
  ScanBarcode,
  ScanLine,
  Search,
  Sparkles,
  Trash2,
  Upload,
  VideoOff,
  X,
} from 'lucide-vue-next'
import { inventoryApi, medicinesApi } from '@/api'
import { cn } from '@/lib/utils'
import { useBarcodeScanner } from '@/composables/useBarcodeScanner'
import { useOcrCamera } from '@/composables/useOcrCamera'
import {
  UiBadge,
  UiButton,
  UiCard,
  UiConfirmDialog,
  UiDialog,
  UiEmptyState,
  UiInput,
  UiSkeleton,
} from '@/components/ui'

const VIEW_STORAGE_KEY = 'medguard.inventory.view'
const VALID_STATUSES = ['', 'NORMAL', 'EXPIRING', 'EXPIRED']

const LOCATION_PRESETS = [
  '客厅药箱',
  '卧室抽屉',
  '老人床头柜',
  '儿童专用层',
  '玄关抽屉',
]

const UNIT_PRESETS = ['盒', '瓶', '袋', '支']

const DEMO_BARCODES = [
  { label: '999感冒灵', code: '6901234000011' },
  { label: '泰诺', code: '6901234000028' },
  { label: '布洛芬', code: '6901234000059' },
  { label: '头孢克肟', code: '6901234000073' },
  { label: '藿香正气水', code: '6901234000097' },
]

const ADD_MODES = [
  { key: 'manual', label: '手动录入', icon: FileEdit },
  { key: 'barcode', label: '条码扫码', icon: ScanBarcode },
  { key: 'ocr', label: 'OCR 拍照识别', icon: Camera },
]

const route = useRoute()

// Inventory List & Filter State
const loading = ref(false)
const hasLoadedOnce = ref(false)
const loadError = ref('')
const items = ref([])
const allItems = ref([])
const catalog = ref([])
const statusFilter = ref('')
const searchText = ref('')
const consumingIds = reactive({})
const updatingQtyIds = reactive({})

let inventoryRequest = 0
let searchDebounceTimer = null
let suppressSearchDebounce = false

// View Mode (Auto defaults to Card View on mobile <= 768px; persists cleanly on manual toggle)
function readStoredViewMode() {
  try {
    const val = typeof localStorage !== 'undefined' ? localStorage.getItem(VIEW_STORAGE_KEY) : null
    return val === 'card' || val === 'table' ? val : null
  } catch {
    return null
  }
}

function writeStoredViewMode(mode) {
  try {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(VIEW_STORAGE_KEY, mode)
    }
  } catch {
    // Ignore restricted storage contexts
  }
}

function initialViewMode() {
  if (typeof window !== 'undefined' && window.innerWidth <= 768) {
    return 'card'
  }
  return readStoredViewMode() || 'card'
}

const viewMode = ref(initialViewMode())
const userToggledView = ref(false)

function setViewMode(mode) {
  userToggledView.value = true
  viewMode.value = mode
  writeStoredViewMode(mode)
}

function handleViewportResize() {
  if (typeof window === 'undefined') return
  if (window.innerWidth <= 768 && !userToggledView.value) {
    viewMode.value = 'card'
  }
}

// Computed Status Counts & Expired Snapshot
const statusCounts = computed(() => {
  const list = allItems.value
  let normal = 0
  let expiring = 0
  let expired = 0
  for (const item of list) {
    if (item.status === 'NORMAL') normal++
    else if (item.status === 'EXPIRING') expiring++
    else if (item.status === 'EXPIRED') expired++
  }
  return {
    all: list.length,
    NORMAL: normal,
    EXPIRING: expiring,
    EXPIRED: expired,
  }
})

const expiredItems = computed(() =>
  allItems.value.filter((item) => item.status === 'EXPIRED'),
)

const statusTabs = computed(() => [
  {
    value: '',
    label: '全部',
    count: statusCounts.value.all,
    activeCountClass: 'bg-zinc-100 text-zinc-700 dark:bg-zinc-700 dark:text-zinc-200',
    idleCountClass: 'text-zinc-400 dark:text-zinc-500',
  },
  {
    value: 'NORMAL',
    label: '正常',
    count: statusCounts.value.NORMAL,
    activeCountClass: 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/70 dark:text-emerald-300',
    idleCountClass: 'text-zinc-400 dark:text-zinc-500',
  },
  {
    value: 'EXPIRING',
    label: '临期',
    count: statusCounts.value.EXPIRING,
    activeCountClass: 'bg-amber-50 text-amber-700 dark:bg-amber-950/70 dark:text-amber-300',
    idleCountClass:
      statusCounts.value.EXPIRING > 0
        ? 'text-amber-600 dark:text-amber-400'
        : 'text-zinc-400 dark:text-zinc-500',
  },
  {
    value: 'EXPIRED',
    label: '已过期',
    count: statusCounts.value.EXPIRED,
    activeCountClass: 'bg-rose-50 text-rose-700 dark:bg-rose-950/70 dark:text-rose-300',
    idleCountClass:
      statusCounts.value.EXPIRED > 0
        ? 'text-rose-600 dark:text-rose-400'
        : 'text-zinc-400 dark:text-zinc-500',
  },
])

const hasActiveFilters = computed(
  () => Boolean(statusFilter.value || searchText.value.trim()),
)

// Expiry Display Metadata (Single source of truth — zero duplicate text)
function expiryMeta(row) {
  if (row.status === 'USED_UP') {
    return {
      pct: 0,
      variant: 'neutral',
      barClass: 'bg-zinc-400 dark:bg-zinc-600',
      label: '已用完',
    }
  }
  if (row.status === 'EXPIRED') {
    return {
      pct: 100,
      variant: 'danger',
      barClass: 'bg-rose-500 dark:bg-rose-500',
      label: `已过期 ${Math.abs(row.days_left)} 天`,
    }
  }
  if (row.status === 'EXPIRING') {
    const pct = Math.max(12, Math.min(35, Math.round((Math.max(row.days_left, 1) / 90) * 100)))
    return {
      pct,
      variant: 'warning',
      barClass: 'bg-amber-500 dark:bg-amber-400',
      label: `临期剩 ${row.days_left} 天`,
    }
  }
  const pct = Math.max(36, Math.min(100, Math.round((Math.max(row.days_left, 1) / 365) * 100)))
  return {
    pct,
    variant: 'safe',
    barClass: 'bg-emerald-500 dark:bg-emerald-400',
    label: `正常 · 剩 ${row.days_left} 天`,
  }
}

function formatIngredientPill(ing) {
  return ing.dose_per_unit_mg ? `${ing.name} ${ing.dose_per_unit_mg}mg` : ing.name
}

function formatOverflowIngredients(list) {
  return list.map(formatIngredientPill).join('、')
}

function formatIngredientsLine(med) {
  return (med?.ingredients || []).map(formatIngredientPill).join(' · ')
}

function isConsumeDisabled(row) {
  return (
    row.quantity <= 0 ||
    row.status === 'EXPIRED' ||
    clearingExpired.value ||
    !!updatingQtyIds[row.id]
  )
}

function consumeDisabledReason(row) {
  if (row.status === 'EXPIRED') return '已过期药品禁止服用，请及时清理'
  if (row.quantity <= 0) return '当前库存已为 0'
  return '记录服药一次并扣减 1 份库存'
}

// Data Fetchers
async function loadInventory() {
  if (searchDebounceTimer) {
    clearTimeout(searchDebounceTimer)
    searchDebounceTimer = null
  }
  const request = ++inventoryRequest
  loading.value = true
  loadError.value = ''

  const statusParam = statusFilter.value || undefined
  const queryParam = searchText.value.trim() || undefined

  try {
    if (!statusParam && !queryParam) {
      const records = await inventoryApi.list({})
      if (request !== inventoryRequest) return
      const normalized = Array.isArray(records) ? records : []
      items.value = normalized
      allItems.value = normalized
    } else {
      const [filteredRecords, fullRecords] = await Promise.all([
        inventoryApi.list({ status: statusParam, q: queryParam }),
        inventoryApi.list({}),
      ])
      if (request !== inventoryRequest) return
      items.value = Array.isArray(filteredRecords) ? filteredRecords : []
      allItems.value = Array.isArray(fullRecords) ? fullRecords : []
    }
    hasLoadedOnce.value = true
  } catch {
    if (request === inventoryRequest) {
      loadError.value = '无法加载药箱库存，请确认后端服务运行正常后重试。'
    }
  } finally {
    if (request === inventoryRequest) {
      loading.value = false
    }
  }
}

async function loadCatalog() {
  try {
    const list = await medicinesApi.list()
    catalog.value = Array.isArray(list) ? list : []
  } catch {
    // Non-blocking: catalog can retry when dialog opens
  }
}

function selectStatus(status) {
  if (statusFilter.value === status) return
  statusFilter.value = status
  loadInventory()
}

function resetFilters() {
  suppressSearchDebounce = true
  statusFilter.value = ''
  searchText.value = ''
  suppressSearchDebounce = false
  loadInventory()
}

// Quantity Update & Consume
async function updateQty(row, nextVal) {
  if (nextVal === null || nextVal === undefined || nextVal === row.quantity) return
  if (updatingQtyIds[row.id] || clearingExpired.value) return
  const clamped = Math.max(0, Math.min(99, Number(nextVal)))
  updatingQtyIds[row.id] = true
  try {
    await inventoryApi.update(row.id, { quantity: clamped })
    await loadInventory()
  } catch {
    toast.error('库存数量更新失败，请重试')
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
    if (remaining === 0) {
      toast.info(`已服药 -1：「${row.medicine.name}」已用完`)
    } else {
      toast.success(`已服药 -1：「${row.medicine.name}」剩余 ${remaining} ${row.unit || '盒'}`)
    }
    await loadInventory()
  } catch (err) {
    const code = err?.response?.status
    if (code === 409 || code === 422) {
      toast.warning('该药品库存已为 0，无法继续扣减')
      await loadInventory()
    } else {
      toast.error('服药扣减失败，请重试')
    }
  } finally {
    delete consumingIds[row.id]
  }
}

// Batch Clear Expired Dialog
const batchClearOpen = ref(false)
const clearingExpired = ref(false)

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
    if (count > 0) {
      toast.success(`已清理 ${count} 条过期药品记录`)
    } else {
      toast.info('药箱中已无待清理的过期药品')
    }
    batchClearOpen.value = false
    await loadInventory()
  } catch {
    toast.error('批量清理过期药品失败，请重试')
  } finally {
    clearingExpired.value = false
  }
}

// Single Delete Confirm Dialog
const deleteDialogOpen = ref(false)
const deleteTarget = ref(null)
const deletingItem = ref(false)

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
  } catch {
    toast.error('删除失败，请重试')
  } finally {
    deletingItem.value = false
  }
}

// Add / Edit Dialog & Intake State
const dialogOpen = ref(false)
const editingItem = ref(null)
const addMode = ref('barcode')
const barcodeInput = ref('')
const barcodeFeedback = ref('')
const barcodeMatchedMed = ref(null)
const ocrHint = ref('')
const ocrNote = ref('')
const needsManualConfirm = ref(false)
const recognizing = ref(false)
const submitting = ref(false)
const intakeBusy = computed(() => recognizing.value || submitting.value)

const barcodeFileInputRef = ref(null)
const ocrFileInputRef = ref(null)

const form = reactive({
  medicine_id: null,
  expiry_date: '',
  quantity: 1,
  unit: '盒',
  location: '客厅药箱',
  batch_no: '',
})

const minQuantity = computed(() => (editingItem.value ? 0 : 1))

// Searchable Medicine Combobox State
const medComboboxRef = ref(null)
const medSearchQuery = ref('')
const medDropdownOpen = ref(false)
const medHighlightIdx = ref(0)

const selectedMedicine = computed(() => {
  if (!form.medicine_id) return null
  return catalog.value.find((m) => m.id === form.medicine_id) || barcodeMatchedMed.value || null
})

const filteredCatalog = computed(() => {
  const kw = medSearchQuery.value.trim().toLowerCase()
  if (!kw) return catalog.value
  return catalog.value.filter((med) => {
    const ingText = (med.ingredients || []).map((i) => `${i.name} ${i.category || ''}`).join(' ')
    const haystack = `${med.name} ${med.generic_name || ''} ${med.specification || ''} ${med.barcode || ''} ${ingText}`.toLowerCase()
    return haystack.includes(kw)
  })
})

watch(medSearchQuery, () => {
  medHighlightIdx.value = 0
  if (medSearchQuery.value && !medDropdownOpen.value) {
    medDropdownOpen.value = true
  }
})

function openMedDropdown() {
  medDropdownOpen.value = true
  medHighlightIdx.value = 0
}

function toggleMedDropdown() {
  medDropdownOpen.value = !medDropdownOpen.value
  if (medDropdownOpen.value) medHighlightIdx.value = 0
}

function selectMedicine(med) {
  form.medicine_id = med.id
  medSearchQuery.value = ''
  medDropdownOpen.value = false
}

function clearSelectedMedicine() {
  form.medicine_id = null
  barcodeMatchedMed.value = null
  medSearchQuery.value = ''
  medDropdownOpen.value = true
}

function handleMedKeydown(event) {
  const list = filteredCatalog.value
  if (event.key === 'ArrowDown') {
    event.preventDefault()
    if (!medDropdownOpen.value) {
      medDropdownOpen.value = true
      medHighlightIdx.value = 0
      return
    }
    if (list.length) {
      medHighlightIdx.value = (medHighlightIdx.value + 1) % list.length
    }
  } else if (event.key === 'ArrowUp') {
    event.preventDefault()
    if (list.length) {
      medHighlightIdx.value = (medHighlightIdx.value - 1 + list.length) % list.length
    }
  } else if (event.key === 'Enter' && medDropdownOpen.value && list[medHighlightIdx.value]) {
    event.preventDefault()
    selectMedicine(list[medHighlightIdx.value])
  } else if (event.key === 'Escape' && medDropdownOpen.value) {
    event.preventDefault()
    event.stopPropagation()
    medDropdownOpen.value = false
  }
}

function handleDocumentPointerDown(event) {
  if (!medDropdownOpen.value || !medComboboxRef.value) return
  if (!medComboboxRef.value.contains(event.target)) {
    medDropdownOpen.value = false
  }
}

// Camera Composables (Cross-Exclusive Camera Lifecycle)
let stopBarcodeRef = async () => {}
let stopOcrRef = async () => {}

const {
  scannerActive,
  scannerStarting,
  barcodeDecoding,
  scannerResolution,
  cameraError,
  availableCameras,
  selectedCameraId,
  startScanner,
  stopScanner,
  captureAndDecode,
  decodeImageFile,
  clearError: clearBarcodeError,
} = useBarcodeScanner({
  readerId: 'medbox-barcode-reader',
  onBeforeStart: () => stopOcrRef(),
  onDecoded: async (code) => {
    barcodeInput.value = code
    toast.success(`已扫描到条码：${code}`)
    await handleBarcodeScan()
  },
})

const {
  ocrCameraActive,
  ocrCameraError,
  videoRef,
  canvasRef,
  capturedFile,
  previewUrl,
  startCamera,
  stopCamera,
  capturePhoto,
  setUploadedFile,
  clearCapture,
  clearError: clearOcrError,
} = useOcrCamera({
  onBeforeStart: () => stopBarcodeRef(),
})

stopBarcodeRef = stopScanner
stopOcrRef = stopCamera

async function stopAllCameras() {
  await Promise.all([stopScanner(), stopCamera()])
}

async function handleCaptureAndDecode() {
  const res = await captureAndDecode()
  if (!res.code && res.message) {
    toast.warning(res.message)
  }
}

function triggerBarcodeFileUpload() {
  barcodeFileInputRef.value?.click()
}

async function handleBarcodeFileChange(event) {
  const file = event.target.files?.[0]
  event.target.value = ''
  if (!file) return
  const res = await decodeImageFile(file)
  if (!res.code && res.message) {
    toast.warning(res.message)
  }
}

function triggerOcrFileUpload() {
  ocrFileInputRef.value?.click()
}

function onOcrFileChange(event) {
  const file = event.target.files?.[0] || null
  event.target.value = ''
  setUploadedFile(file)
}

async function handleCaptureOcrPhoto() {
  const res = await capturePhoto()
  if (res.reason === 'ok') {
    toast.success(res.message || '已拍摄药盒照片，可点击「开始 OCR 解析」提取信息')
  } else if (res.message) {
    toast.warning(res.message)
  }
}

// Barcode Lookup & OCR Extraction
async function quickScan(code) {
  if (intakeBusy.value) return
  barcodeInput.value = code
  await handleBarcodeScan()
}

async function handleBarcodeScan() {
  if (intakeBusy.value) return
  const code = barcodeInput.value.trim()
  if (!code) {
    toast.warning('请输入或扫描条形码')
    return
  }
  recognizing.value = true
  barcodeFeedback.value = ''
  try {
    const res = await medicinesApi.scanBarcode(code)
    const matched = res?.found && res.medicine ? res.medicine : null
    if (matched) {
      if (matched.id !== form.medicine_id) {
        form.expiry_date = ''
      }
      form.medicine_id = matched.id
      barcodeMatchedMed.value = matched
      medSearchQuery.value = ''
      medDropdownOpen.value = false
      needsManualConfirm.value = true
      ocrNote.value = ''
      toast.success(res.message || `已识别药品：${matched.name}`)
    } else {
      barcodeMatchedMed.value = null
      barcodeFeedback.value =
        res?.message || '未在本地标准药品库中匹配到该条形码，请核对条码或切换手动录入。'
      toast.warning(barcodeFeedback.value)
    }
  } catch {
    barcodeFeedback.value = '条码查询失败，请重试或手动选择药品。'
    toast.error('条码查询失败，请重试或手动选择药品')
  } finally {
    recognizing.value = false
  }
}

async function handleOcr() {
  if (intakeBusy.value) return
  if (!capturedFile.value && !ocrHint.value.trim()) {
    toast.warning('请先拍摄/上传药盒照片，或填写补充关键词提示')
    return
  }
  const fd = new FormData()
  if (capturedFile.value) fd.append('file', capturedFile.value)
  fd.append('hint_text', ocrHint.value.trim())

  recognizing.value = true
  try {
    const draft = await medicinesApi.ocrExtract(fd)
    ocrNote.value = draft?.note || ''
    needsManualConfirm.value = Boolean(draft?.needs_manual_confirm ?? true)

    if (draft?.matched_medicine_id) {
      form.medicine_id = draft.matched_medicine_id
      medSearchQuery.value = ''
      medDropdownOpen.value = false
    } else {
      form.medicine_id = null
    }
    form.expiry_date = draft?.expiry_date || ''
    if (draft?.batch_no) form.batch_no = draft.batch_no
    if (draft?.location) form.location = draft.location
    if (typeof draft?.quantity === 'number' && draft.quantity >= 1) {
      form.quantity = draft.quantity
    }

    if (draft?.matched_medicine_id) {
      toast.success(`已提取草稿：${draft.name || '已匹配标准药品'}，请核对后入库`)
    } else {
      toast.info('已提取草稿，请手动选择标准药品并核对有效期')
    }
  } catch {
    toast.error('OCR 解析失败，请重试或手动填写')
  } finally {
    recognizing.value = false
  }
}

// Form Stepper & Dialog Lifecycle
function stepFormQuantity(delta) {
  const current = Number.isFinite(Number(form.quantity)) ? Number(form.quantity) : minQuantity.value
  form.quantity = Math.max(minQuantity.value, Math.min(99, current + delta))
}

function clampFormQuantity() {
  const parsed = Number.parseInt(String(form.quantity), 10)
  if (!Number.isFinite(parsed)) {
    form.quantity = minQuantity.value
  } else {
    form.quantity = Math.max(minQuantity.value, Math.min(99, parsed))
  }
}

function resetIntakeTransientState() {
  clearBarcodeError()
  clearOcrError()
  clearCapture()
  barcodeInput.value = ''
  barcodeFeedback.value = ''
  barcodeMatchedMed.value = null
  ocrHint.value = ''
  ocrNote.value = ''
  needsManualConfirm.value = false
  medSearchQuery.value = ''
  medDropdownOpen.value = false
  medHighlightIdx.value = 0
}

function openAddDialog() {
  editingItem.value = null
  resetIntakeTransientState()
  addMode.value = 'barcode'
  form.medicine_id = null
  form.expiry_date = ''
  form.quantity = 1
  form.unit = '盒'
  form.location = '客厅药箱'
  form.batch_no = ''
  if (!catalog.value.length) {
    loadCatalog()
  }
  dialogOpen.value = true
}

function openEditDialog(row) {
  editingItem.value = row
  resetIntakeTransientState()
  form.medicine_id = row.medicine_id
  form.expiry_date = row.expiry_date || ''
  form.quantity = row.quantity ?? 1
  form.unit = row.unit || '盒'
  form.location = row.location || '客厅药箱'
  form.batch_no = row.batch_no || ''
  dialogOpen.value = true
}

function handleDialogClosed() {
  stopAllCameras()
  medDropdownOpen.value = false
}

async function submitInventory() {
  if (intakeBusy.value) return
  clampFormQuantity()

  if (!editingItem.value && !form.medicine_id) {
    toast.warning('请选择标准药品')
    medDropdownOpen.value = true
    return
  }
  if (!form.expiry_date) {
    toast.warning('请填写有效期至日期')
    return
  }

  submitting.value = true
  try {
    if (editingItem.value) {
      await inventoryApi.update(editingItem.value.id, {
        expiry_date: form.expiry_date,
        quantity: form.quantity,
        unit: form.unit || '盒',
        location: form.location.trim() || '客厅药箱',
        batch_no: form.batch_no.trim(),
      })
      toast.success(`已更新「${editingItem.value.medicine.name}」`)
    } else {
      await inventoryApi.create({
        medicine_id: form.medicine_id,
        expiry_date: form.expiry_date,
        quantity: form.quantity,
        unit: form.unit || '盒',
        location: form.location.trim() || '客厅药箱',
        batch_no: form.batch_no.trim(),
      })
      toast.success('药品已成功入库')
    }

    dialogOpen.value = false
    await loadInventory().catch(() => {
      toast.warning('保存成功，但库存列表刷新失败，请手动重试')
    })
  } catch (error) {
    if (error?.response?.status >= 400 && error.response.status < 500) {
      toast.error(error?.response?.data?.detail || '资料未通过校验，请检查所填内容')
    } else {
      toast.error('保存未能确认，请先查看库存列表后再决定是否重试')
    }
  } finally {
    submitting.value = false
  }
}

// Route Query Sync (`?q=...` from CommandPalette & `?status=...`)
function applyRouteQuery(query, allowClear = false) {
  let changed = false
  if (typeof query.q === 'string' || allowClear) {
    const nextQ = typeof query.q === 'string' ? query.q : ''
    if (searchText.value !== nextQ) {
      suppressSearchDebounce = true
      searchText.value = nextQ
      suppressSearchDebounce = false
      changed = true
    }
  }
  if (typeof query.status === 'string' || allowClear) {
    const normalized = typeof query.status === 'string' ? query.status.toUpperCase() : ''
    const target = VALID_STATUSES.includes(normalized) ? normalized : ''
    if (statusFilter.value !== target) {
      statusFilter.value = target
      changed = true
    }
  }
  return changed
}

watch(
  () => [route.query.q, route.query.status],
  () => {
    const changed = applyRouteQuery(route.query, true)
    if (changed) {
      loadInventory()
    }
  },
)

watch(searchText, () => {
  if (suppressSearchDebounce) return
  if (searchDebounceTimer) clearTimeout(searchDebounceTimer)
  searchDebounceTimer = setTimeout(() => {
    searchDebounceTimer = null
    loadInventory()
  }, 260)
})

watch(addMode, () => {
  stopAllCameras()
})

watch(dialogOpen, (open) => {
  if (!open) {
    stopAllCameras()
    medDropdownOpen.value = false
  }
})

onMounted(() => {
  if (typeof window !== 'undefined') {
    window.addEventListener('resize', handleViewportResize)
  }
  if (typeof document !== 'undefined') {
    document.addEventListener('pointerdown', handleDocumentPointerDown)
  }
  applyRouteQuery(route.query)
  loadInventory()
  loadCatalog()
})

onBeforeUnmount(() => {
  if (searchDebounceTimer) {
    clearTimeout(searchDebounceTimer)
    searchDebounceTimer = null
  }
  if (typeof window !== 'undefined') {
    window.removeEventListener('resize', handleViewportResize)
  }
  if (typeof document !== 'undefined') {
    document.removeEventListener('pointerdown', handleDocumentPointerDown)
  }
  stopAllCameras()
})
</script>

<style scoped>
.no-scrollbar {
  scrollbar-width: none;
}
.no-scrollbar::-webkit-scrollbar {
  display: none;
}

.barcode-reader :deep(video) {
  width: 100%;
  border-radius: 0.5rem;
  object-fit: cover;
}
</style>
