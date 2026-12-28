<template>
  <div class="space-y-5">
    <!-- Clean Header + Primary CTA -->
    <div class="flex flex-col gap-3.5 sm:flex-row sm:items-end sm:justify-between">
      <div class="min-w-0">
        <div class="flex flex-wrap items-baseline gap-2.5">
          <h2 class="text-lg font-semibold tracking-tight text-zinc-950 sm:text-xl dark:text-zinc-50">
            家庭成员健康与禁忌档案
          </h2>
          <span class="num-tabular text-xs font-medium text-zinc-400 dark:text-zinc-400">
            共 {{ members.length }} 位
          </span>
        </div>
        <p class="mt-1 text-xs leading-relaxed text-zinc-500 sm:text-sm dark:text-zinc-400">
          记录过敏史、慢病史与特殊人群标签，规则引擎将在多药冲突检测与按症状找药时自动拦截禁忌。
        </p>
      </div>

      <UiButton
        variant="default"
        size="md"
        class="w-full shrink-0 sm:w-auto"
        @click="openCreate"
      >
        <Plus class="h-4 w-4 shrink-0" aria-hidden="true" />
        <span>新增家庭成员</span>
      </UiButton>
    </div>

    <!-- Minimalist Segmented Filter Bar -->
    <div
      class="inline-flex max-w-full flex-wrap items-center gap-1 rounded-xl border border-zinc-200/80 bg-zinc-100/75 p-1 dark:border-zinc-800 dark:bg-zinc-900/75"
      role="tablist"
      aria-label="成员筛选"
    >
      <button
        v-for="pill in filterPills"
        :key="pill.key"
        type="button"
        role="tab"
        :aria-selected="activeFilter === pill.key"
        :class="[
          'inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-zinc-900/15 sm:text-[13px] dark:focus-visible:ring-zinc-100/20',
          activeFilter === pill.key
            ? 'bg-white text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-800 dark:text-zinc-50'
            : 'text-zinc-600 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-100',
        ]"
        @click="activeFilter = pill.key"
      >
        <span>{{ pill.label }}</span>
        <span
          class="num-tabular text-[11px]"
          :class="
            activeFilter === pill.key
              ? 'text-zinc-500 dark:text-zinc-300'
              : 'text-zinc-400 dark:text-zinc-400'
          "
        >
          {{ pill.count }}
        </span>
      </button>
    </div>

    <!-- Load Error State -->
    <UiCard
      v-if="loadFailed && members.length === 0 && !initialLoading"
      padding="md"
      class="border-rose-200/90 bg-rose-50/70 dark:border-rose-900/60 dark:bg-rose-950/30"
    >
      <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div class="flex items-start gap-3">
          <AlertCircle class="mt-0.5 h-4.5 w-4.5 shrink-0 text-rose-600 dark:text-rose-400" />
          <div>
            <h3 class="text-sm font-semibold text-rose-950 dark:text-rose-100">
              家庭成员列表加载失败
            </h3>
            <p class="mt-0.5 text-xs text-rose-700/90 dark:text-rose-300/85">
              {{ loadError || '请确认后端服务正常运行后重新尝试加载。' }}
            </p>
          </div>
        </div>
        <UiButton
          variant="outline"
          size="sm"
          class="shrink-0 self-start sm:self-center"
          @click="loadMembers"
        >
          重新加载
        </UiButton>
      </div>
    </UiCard>

    <!-- Initial Loading Skeleton -->
    <div v-else-if="initialLoading" class="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
      <UiCard v-for="n in 3" :key="n" padding="md" class="space-y-4">
        <div class="flex items-center gap-3">
          <UiSkeleton class="h-10 w-10 shrink-0" rounded="full" />
          <div class="flex-1 space-y-2">
            <UiSkeleton class="h-4 w-24" />
            <UiSkeleton class="h-3 w-36" />
          </div>
        </div>
        <div class="space-y-2.5 border-t border-zinc-100 pt-3.5 dark:border-zinc-800/80">
          <UiSkeleton class="h-5 w-full" />
          <UiSkeleton class="h-5 w-3/4" />
        </div>
      </UiCard>
    </div>

    <!-- Empty State -->
    <UiCard v-else-if="filteredMembers.length === 0" padding="md">
      <UiEmptyState
        :icon="Users"
        :title="
          members.length === 0
            ? '暂未创建家庭成员档案'
            : '当前筛选条件下没有匹配的家庭成员'
        "
        :description="
          members.length === 0
            ? '点击右上角添加第一位家庭成员，录入过敏史与慢病史以启用个体化用药禁忌拦截。'
            : '可以切换其他筛选条件，或查看全部成员档案。'
        "
      >
        <template #action>
          <UiButton
            v-if="activeFilter !== 'all'"
            variant="outline"
            size="sm"
            @click="activeFilter = 'all'"
          >
            查看全部成员
          </UiButton>
          <UiButton v-else variant="default" size="sm" @click="openCreate">
            <Plus class="h-4 w-4" />
            <span>新增家庭成员</span>
          </UiButton>
        </template>
      </UiEmptyState>
    </UiCard>

    <!-- Minimal Member Cards Grid -->
    <div
      v-else
      class="grid grid-cols-1 gap-4 transition-opacity duration-150 md:grid-cols-2 xl:grid-cols-3"
      :class="{ 'opacity-65': loading }"
    >
      <UiCard
        v-for="m in filteredMembers"
        :key="m.id"
        padding="none"
        class="flex flex-col justify-between overflow-hidden transition-colors duration-150 hover:border-zinc-300 dark:hover:border-zinc-700"
      >
        <div class="flex flex-1 flex-col p-5">
          <!-- Member Identity Row -->
          <div class="flex items-start gap-3.5">
            <div
              class="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-zinc-200/90 bg-zinc-100 text-sm font-semibold text-zinc-700 dark:border-zinc-700/80 dark:bg-zinc-800 dark:text-zinc-200"
              aria-hidden="true"
            >
              {{ avatarChar(m.name) }}
            </div>

            <div class="min-w-0 flex-1">
              <div class="flex items-center justify-between gap-2">
                <h3
                  class="truncate text-base font-semibold tracking-tight text-zinc-950 dark:text-zinc-50"
                >
                  {{ m.name }}
                </h3>
              </div>

              <div
                class="mt-0.5 flex flex-wrap items-center gap-x-1.5 gap-y-0.5 text-xs text-zinc-500 dark:text-zinc-400"
              >
                <span>{{ ageLabel(m.age_group) }}</span>
                <span class="text-zinc-300 dark:text-zinc-700" aria-hidden="true">·</span>
                <span>{{ roleLabel(m.role) }}</span>
              </div>
            </div>
          </div>

          <!-- 2-Row Key-Value Health Tags -->
          <div
            class="mt-4 space-y-2.5 border-t border-zinc-100 pt-3.5 dark:border-zinc-800/80"
          >
            <div class="flex items-start gap-3">
              <span
                class="w-12 shrink-0 pt-0.5 text-xs font-medium text-zinc-400 dark:text-zinc-400"
              >
                过敏史
              </span>
              <div class="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
                <template v-if="(m.allergies || []).length > 0">
                  <UiBadge
                    v-for="a in m.allergies"
                    :key="a"
                    variant="danger"
                    size="sm"
                  >
                    {{ a }}
                  </UiBadge>
                </template>
                <span v-else class="text-xs text-zinc-400 dark:text-zinc-400">
                  无已知过敏
                </span>
              </div>
            </div>

            <div class="flex items-start gap-3">
              <span
                class="w-12 shrink-0 pt-0.5 text-xs font-medium text-zinc-400 dark:text-zinc-400"
              >
                慢病史
              </span>
              <div class="flex min-w-0 flex-1 flex-wrap items-center gap-1.5">
                <template v-if="(m.chronic_diseases || []).length > 0">
                  <UiBadge
                    v-for="d in m.chronic_diseases"
                    :key="d"
                    variant="warning"
                    size="sm"
                  >
                    {{ d }}
                  </UiBadge>
                </template>
                <span v-else class="text-xs text-zinc-400 dark:text-zinc-400">
                  无慢病记录
                </span>
              </div>
            </div>
          </div>

          <!-- Quiet Note Line -->
          <p
            v-if="m.notes"
            class="mt-3.5 border-t border-dashed border-zinc-100 pt-2.5 text-xs leading-relaxed text-zinc-500 dark:border-zinc-800/80 dark:text-zinc-400"
          >
            <span class="font-medium text-zinc-600 dark:text-zinc-300">备注：</span>{{ m.notes }}
          </p>
        </div>

        <!-- Subtle Card Action Footer -->
        <div
          class="flex flex-wrap items-center justify-between gap-2 border-t border-zinc-100 bg-zinc-50/45 px-4 py-2 dark:border-zinc-800/80 dark:bg-zinc-900/35"
        >
          <span
            class="inline-flex items-center gap-1.5 text-xs text-zinc-500 dark:text-zinc-400"
          >
            <Shield
              class="h-3.5 w-3.5 shrink-0"
              :class="
                guardCount(m) > 0
                  ? 'text-emerald-600 dark:text-emerald-400'
                  : 'text-zinc-400 dark:text-zinc-400'
              "
              aria-hidden="true"
            />
            <span class="num-tabular">
              {{ guardCount(m) > 0 ? `${guardCount(m)} 项禁忌守护` : '常规规则守护' }}
            </span>
          </span>

          <div class="flex items-center gap-1">
            <UiButton
              variant="ghost"
              size="sm"
              class="text-zinc-600 hover:text-zinc-950 dark:text-zinc-300 dark:hover:text-zinc-50"
              :title="`为「${m.name}」按症状找安全可用药`"
              @click="goToMemberSymptom(m)"
            >
              <Stethoscope class="h-3.5 w-3.5" aria-hidden="true" />
              <span>找药</span>
            </UiButton>
            <UiButton
              variant="ghost"
              size="sm"
              class="text-zinc-600 hover:text-zinc-950 dark:text-zinc-300 dark:hover:text-zinc-50"
              :title="`为「${m.name}」排查多药冲突`"
              @click="goToMemberConflict(m)"
            >
              <ShieldAlert class="h-3.5 w-3.5" aria-hidden="true" />
              <span>测冲突</span>
            </UiButton>
            <span class="mx-0.5 h-3.5 w-px bg-zinc-200 dark:bg-zinc-800" aria-hidden="true" />
            <UiButton
              variant="ghost"
              size="icon"
              class="h-8 w-8 text-zinc-500 hover:text-zinc-950 dark:text-zinc-400 dark:hover:text-zinc-50"
              :aria-label="`编辑 ${m.name}`"
              title="编辑档案"
              @click="openEdit(m)"
            >
              <Pencil class="h-3.5 w-3.5" aria-hidden="true" />
            </UiButton>
            <UiButton
              variant="ghost"
              size="icon"
              class="h-8 w-8 text-zinc-400 hover:bg-rose-50 hover:text-rose-600 dark:text-zinc-400 dark:hover:bg-rose-950/40 dark:hover:text-rose-400"
              :aria-label="`删除 ${m.name}`"
              title="删除档案"
              @click="askDelete(m)"
            >
              <Trash2 class="h-3.5 w-3.5" aria-hidden="true" />
            </UiButton>
          </div>
        </div>
      </UiCard>
    </div>

    <!-- Responsive Create / Edit Member Dialog -->
    <UiDialog
      v-model:open="dialogVisible"
      :title="editingId ? '编辑成员档案' : '新增家庭成员'"
      :description="
        editingId
          ? '修改过敏史、慢病史或人群标签后，规则引擎将实时同步最新拦截策略。'
          : '记录家庭成员的过敏史、慢病史和照护标签，实现个性化用药安全拦截。'
      "
      max-width="560px"
      :closable="!saving"
    >
      <form id="member-editor-form" class="space-y-4" @submit.prevent="saveMember">
        <!-- Name -->
        <div class="space-y-1.5">
          <label
            for="member-name-input"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            成员称呼
            <span class="text-rose-500" aria-hidden="true">*</span>
          </label>
          <UiInput
            id="member-name-input"
            v-model="form.name"
            placeholder="如：爷爷、宝宝、妈妈"
            :maxlength="32"
            clearable
            :disabled="saving"
          />
        </div>

        <!-- Role + Age Group -->
        <div class="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
          <div class="space-y-1.5">
            <label
              for="member-role-select"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              家庭角色
            </label>
            <div class="relative">
              <select
                id="member-role-select"
                v-model="form.role"
                :disabled="saving"
                class="h-9 w-full cursor-pointer appearance-none rounded-lg border border-zinc-200 bg-white pr-8 pl-3 text-sm text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.02)] transition-all duration-150 focus:border-zinc-400 focus:outline-none focus:ring-2 focus:ring-zinc-900/10 disabled:cursor-not-allowed disabled:opacity-55 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:focus:border-zinc-600 dark:focus:ring-zinc-100/10"
              >
                <option value="admin">家庭管理员</option>
                <option value="member">普通成员</option>
                <option value="care">被照护人（老人/儿童）</option>
              </select>
              <ChevronDown
                class="pointer-events-none absolute top-1/2 right-2.5 h-4 w-4 -translate-y-1/2 text-zinc-400"
                aria-hidden="true"
              />
            </div>
          </div>

          <div class="space-y-1.5">
            <label
              for="member-age-select"
              class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              人群标签
            </label>
            <div class="relative">
              <select
                id="member-age-select"
                v-model="form.age_group"
                :disabled="saving"
                class="h-9 w-full cursor-pointer appearance-none rounded-lg border border-zinc-200 bg-white pr-8 pl-3 text-sm text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.02)] transition-all duration-150 focus:border-zinc-400 focus:outline-none focus:ring-2 focus:ring-zinc-900/10 disabled:cursor-not-allowed disabled:opacity-55 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:focus:border-zinc-600 dark:focus:ring-zinc-100/10"
              >
                <option value="adult">成人</option>
                <option value="child">儿童</option>
                <option value="elder">老人</option>
                <option value="pregnant">孕妇/哺乳期</option>
              </select>
              <ChevronDown
                class="pointer-events-none absolute top-1/2 right-2.5 h-4 w-4 -translate-y-1/2 text-zinc-400"
                aria-hidden="true"
              />
            </div>
          </div>
        </div>

        <!-- Allergies Interactive Tag Picker -->
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label
              for="member-allergy-input"
              class="text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              过敏史
            </label>
            <span class="text-[11px] text-zinc-400 dark:text-zinc-400">
              点击常用项快速添加，或自定义输入
            </span>
          </div>

          <!-- Selected Removable Allergy Chips -->
          <div v-if="form.allergies.length > 0" class="flex flex-wrap gap-1.5">
            <span
              v-for="tag in form.allergies"
              :key="tag"
              class="inline-flex items-center gap-1 rounded-md border border-rose-200/80 bg-rose-50 py-0.5 pr-1 pl-2 text-xs font-medium text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/50 dark:text-rose-300"
            >
              <span>{{ tag }}</span>
              <button
                type="button"
                data-compact
                :aria-label="`移除过敏项 ${tag}`"
                class="inline-flex h-4 w-4 cursor-pointer items-center justify-center rounded text-rose-500 transition-colors hover:bg-rose-200/60 hover:text-rose-800 dark:text-rose-300 dark:hover:bg-rose-900/60"
                @click="removeTag('allergies', tag)"
              >
                <X class="h-3 w-3" />
              </button>
            </span>
          </div>

          <!-- Preset Quick-Add Pills -->
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="preset in ALLERGY_PRESETS"
              :key="preset"
              type="button"
              :disabled="saving"
              :class="[
                'inline-flex cursor-pointer items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium transition-colors',
                form.allergies.includes(preset)
                  ? 'border-rose-200 bg-rose-50/70 text-rose-700 dark:border-rose-800/60 dark:bg-rose-950/40 dark:text-rose-300'
                  : 'border-zinc-200/80 bg-zinc-50/80 text-zinc-600 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-900 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
              ]"
              @click="togglePreset('allergies', preset)"
            >
              <Check v-if="form.allergies.includes(preset)" class="h-3 w-3" aria-hidden="true" />
              <Plus v-else class="h-3 w-3 opacity-60" aria-hidden="true" />
              <span>{{ preset }}</span>
            </button>
          </div>

          <!-- Custom Input + Add -->
          <div class="flex items-center gap-2">
            <UiInput
              id="member-allergy-input"
              v-model="allergyInput"
              placeholder="输入其他过敏药物后按回车添加"
              :disabled="saving"
              @enter="onTagInputEnter('allergies', $event)"
            />
            <UiButton
              variant="outline"
              size="md"
              class="shrink-0"
              :disabled="saving || !allergyInput.trim()"
              @click="addCustomTag('allergies')"
            >
              添加
            </UiButton>
          </div>
        </div>

        <!-- Chronic Diseases Interactive Tag Picker -->
        <div class="space-y-2">
          <div class="flex items-center justify-between gap-2">
            <label
              for="member-chronic-input"
              class="text-xs font-medium text-zinc-700 dark:text-zinc-300"
            >
              慢病史
            </label>
            <span class="text-[11px] text-zinc-400 dark:text-zinc-400">
              用于自动排查用药禁忌证
            </span>
          </div>

          <!-- Selected Removable Chronic Chips -->
          <div v-if="form.chronic_diseases.length > 0" class="flex flex-wrap gap-1.5">
            <span
              v-for="tag in form.chronic_diseases"
              :key="tag"
              class="inline-flex items-center gap-1 rounded-md border border-amber-200/80 bg-amber-50 py-0.5 pr-1 pl-2 text-xs font-medium text-amber-700 dark:border-amber-800/60 dark:bg-amber-950/50 dark:text-amber-300"
            >
              <span>{{ tag }}</span>
              <button
                type="button"
                data-compact
                :aria-label="`移除慢病项 ${tag}`"
                class="inline-flex h-4 w-4 cursor-pointer items-center justify-center rounded text-amber-600 transition-colors hover:bg-amber-200/60 hover:text-amber-900 dark:text-amber-300 dark:hover:bg-amber-900/60"
                @click="removeTag('chronic_diseases', tag)"
              >
                <X class="h-3 w-3" />
              </button>
            </span>
          </div>

          <!-- Preset Quick-Add Pills -->
          <div class="flex flex-wrap gap-1.5">
            <button
              v-for="preset in CHRONIC_PRESETS"
              :key="preset"
              type="button"
              :disabled="saving"
              :class="[
                'inline-flex cursor-pointer items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium transition-colors',
                form.chronic_diseases.includes(preset)
                  ? 'border-amber-200 bg-amber-50/70 text-amber-700 dark:border-amber-800/60 dark:bg-amber-950/40 dark:text-amber-300'
                  : 'border-zinc-200/80 bg-zinc-50/80 text-zinc-600 hover:border-zinc-300 hover:bg-zinc-100 hover:text-zinc-900 dark:border-zinc-800 dark:bg-zinc-900/70 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800',
              ]"
              @click="togglePreset('chronic_diseases', preset)"
            >
              <Check
                v-if="form.chronic_diseases.includes(preset)"
                class="h-3 w-3"
                aria-hidden="true"
              />
              <Plus v-else class="h-3 w-3 opacity-60" aria-hidden="true" />
              <span>{{ preset }}</span>
            </button>
          </div>

          <!-- Custom Input + Add -->
          <div class="flex items-center gap-2">
            <UiInput
              id="member-chronic-input"
              v-model="chronicInput"
              placeholder="输入其他慢病史后按回车添加"
              :disabled="saving"
              @enter="onTagInputEnter('chronic_diseases', $event)"
            />
            <UiButton
              variant="outline"
              size="md"
              class="shrink-0"
              :disabled="saving || !chronicInput.trim()"
              @click="addCustomTag('chronic_diseases')"
            >
              添加
            </UiButton>
          </div>
        </div>

        <!-- Notes -->
        <div class="space-y-1.5">
          <label
            for="member-notes-textarea"
            class="block text-xs font-medium text-zinc-700 dark:text-zinc-300"
          >
            备注
          </label>
          <textarea
            id="member-notes-textarea"
            v-model="form.notes"
            rows="2"
            :disabled="saving"
            placeholder="记录日常长期服药或特殊注意事项"
            class="w-full resize-y rounded-lg border border-zinc-200 bg-white px-3 py-2 text-sm text-zinc-950 shadow-[0_1px_2px_rgba(0,0,0,0.02)] transition-all duration-150 placeholder:text-zinc-400 focus:border-zinc-400 focus:outline-none focus:ring-2 focus:ring-zinc-900/10 disabled:cursor-not-allowed disabled:opacity-55 dark:border-zinc-800 dark:bg-[#111113] dark:text-zinc-50 dark:placeholder:text-zinc-400 dark:focus:border-zinc-600 dark:focus:ring-zinc-100/10"
          />
        </div>
      </form>

      <template #footer>
        <UiButton variant="outline" :disabled="saving" @click="dialogVisible = false">
          取消
        </UiButton>
        <UiButton
          variant="default"
          type="submit"
          form="member-editor-form"
          :loading="saving"
        >
          保存档案
        </UiButton>
      </template>
    </UiDialog>

    <!-- Delete Confirmation Dialog -->
    <UiConfirmDialog
      v-model:open="deleteDialogOpen"
      title="确认删除成员档案"
      :description="deleteConfirmDescription"
      confirm-text="确认删除"
      cancel-text="取消"
      :destructive="true"
      :loading="deleting"
      @confirm="confirmDelete"
    />
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'
import {
  AlertCircle,
  Check,
  ChevronDown,
  Pencil,
  Plus,
  Shield,
  ShieldAlert,
  Stethoscope,
  Trash2,
  Users,
  X,
} from 'lucide-vue-next'
import { extractApiError, membersApi } from '@/api'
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

const ALLERGY_PRESETS = ['青霉素', '头孢', '阿司匹林', '磺胺类']
const CHRONIC_PRESETS = ['高血压', '胃溃疡', '哮喘', '严重肝肾功能不全']

const router = useRouter()

function goToMemberSymptom(m) {
  router.push({ path: '/symptom', query: { member_id: String(m.id) } })
}

function goToMemberConflict(m) {
  router.push({ path: '/conflict', query: { member_id: String(m.id) } })
}

const initialLoading = ref(true)
const loading = ref(false)
const loadFailed = ref(false)
const loadError = ref('')
const saving = ref(false)
const deleting = ref(false)

const members = ref([])
const activeFilter = ref('all')

const dialogVisible = ref(false)
const editingId = ref(null)
const allergyInput = ref('')
const chronicInput = ref('')

const deleteDialogOpen = ref(false)
const deleteTarget = ref(null)

const form = reactive({
  name: '',
  role: 'member',
  age_group: 'adult',
  allergies: [],
  chronic_diseases: [],
  notes: '',
})

const roleLabel = (r) => ({ admin: '管理员', member: '普通成员', care: '被照护人' }[r] || r)
const ageLabel = (a) =>
  ({ adult: '成人', child: '儿童', elder: '老人', pregnant: '孕妇/哺乳期' }[a] || a)

const avatarChar = (name) => {
  const cleaned = String(name || '').trim()
  return cleaned ? cleaned.slice(0, 1) : '员'
}

const guardCount = (m) => (m.allergies || []).length + (m.chronic_diseases || []).length

const isSpecialGroup = (m) => m.age_group === 'elder' || m.age_group === 'child'

const filterPills = computed(() => [
  { key: 'all', label: '全部', count: members.value.length },
  {
    key: 'allergy',
    label: '过敏史',
    count: members.value.filter((m) => (m.allergies || []).length > 0).length,
  },
  {
    key: 'chronic',
    label: '慢病史',
    count: members.value.filter((m) => (m.chronic_diseases || []).length > 0).length,
  },
  {
    key: 'elder_child',
    label: '老人儿童',
    count: members.value.filter(isSpecialGroup).length,
  },
])

const filteredMembers = computed(() => {
  if (activeFilter.value === 'allergy') {
    return members.value.filter((m) => (m.allergies || []).length > 0)
  }
  if (activeFilter.value === 'chronic') {
    return members.value.filter((m) => (m.chronic_diseases || []).length > 0)
  }
  if (activeFilter.value === 'elder_child') {
    return members.value.filter(isSpecialGroup)
  }
  return members.value
})

const deleteConfirmDescription = computed(() => {
  const name = deleteTarget.value?.name
  return name
    ? `确认删除「${name}」的健康档案？删除后其过敏史与慢病史将不再参与用药禁忌拦截。`
    : '确认删除该成员的健康档案？'
})

function togglePreset(field, value) {
  const list = form[field]
  const idx = list.indexOf(value)
  if (idx >= 0) {
    list.splice(idx, 1)
  } else {
    list.push(value)
  }
}

function removeTag(field, value) {
  const idx = form[field].indexOf(value)
  if (idx >= 0) {
    form[field].splice(idx, 1)
  }
}

function onTagInputEnter(field, event) {
  event?.preventDefault?.()
  addCustomTag(field)
}

function addCustomTag(field) {
  const sourceRef = field === 'allergies' ? allergyInput : chronicInput
  const raw = String(sourceRef.value || '').trim()
  if (!raw) return
  const parts = raw
    .split(/[,，、;；]/)
    .map((s) => s.trim())
    .filter(Boolean)
  for (const item of parts) {
    if (!form[field].includes(item)) {
      form[field].push(item)
    }
  }
  sourceRef.value = ''
}

function normalizeTagList(list) {
  const seen = new Set()
  const result = []
  for (const raw of list) {
    const cleaned = String(raw || '').trim()
    if (cleaned && !seen.has(cleaned)) {
      seen.add(cleaned)
      result.push(cleaned)
    }
  }
  return result
}

async function loadMembers() {
  if (!initialLoading.value) loading.value = true
  try {
    members.value = await membersApi.list()
    loadFailed.value = false
    loadError.value = ''
  } catch (err) {
    loadFailed.value = true
    loadError.value = extractApiError(err, '家庭成员列表加载失败，请稍后重试')
    toast.error(loadError.value)
  } finally {
    initialLoading.value = false
    loading.value = false
  }
}

function openCreate() {
  editingId.value = null
  allergyInput.value = ''
  chronicInput.value = ''
  Object.assign(form, {
    name: '',
    role: 'member',
    age_group: 'adult',
    allergies: [],
    chronic_diseases: [],
    notes: '',
  })
  dialogVisible.value = true
}

function openEdit(m) {
  editingId.value = m.id
  allergyInput.value = ''
  chronicInput.value = ''
  Object.assign(form, {
    name: m.name,
    role: m.role || 'member',
    age_group: m.age_group || 'adult',
    allergies: [...(m.allergies || [])],
    chronic_diseases: [...(m.chronic_diseases || [])],
    notes: m.notes || '',
  })
  dialogVisible.value = true
}

async function saveMember() {
  addCustomTag('allergies')
  addCustomTag('chronic_diseases')

  const trimmedName = String(form.name || '').trim()
  if (!trimmedName) {
    toast.warning('请填写成员称呼')
    return
  }
  if (trimmedName.length > 32) {
    toast.warning('成员称呼不能超过 32 个字符')
    return
  }

  saving.value = true
  const payload = {
    name: trimmedName,
    role: form.role,
    age_group: form.age_group,
    allergies: normalizeTagList(form.allergies),
    chronic_diseases: normalizeTagList(form.chronic_diseases),
    notes: String(form.notes || '').trim(),
  }

  try {
    if (editingId.value) {
      await membersApi.update(editingId.value, payload)
      toast.success('成员档案已更新')
    } else {
      await membersApi.create(payload)
      toast.success('成员档案已添加')
    }
    dialogVisible.value = false
    await loadMembers()
  } catch (err) {
    toast.error(extractApiError(err, '保存失败，请检查输入后重试'))
  } finally {
    saving.value = false
  }
}

function askDelete(m) {
  deleteTarget.value = m
  deleteDialogOpen.value = true
}

async function confirmDelete() {
  if (!deleteTarget.value) return
  deleting.value = true
  try {
    await membersApi.remove(deleteTarget.value.id)
    toast.success('已删除成员档案')
    deleteDialogOpen.value = false
    deleteTarget.value = null
    await loadMembers()
  } catch (err) {
    toast.error(extractApiError(err, '删除失败，请稍后重试'))
  } finally {
    deleting.value = false
  }
}

onMounted(loadMembers)
</script>
