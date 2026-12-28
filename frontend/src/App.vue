<template>
  <div class="flex min-h-screen bg-[#FAFAFA] text-zinc-950 dark:bg-[#09090B] dark:text-zinc-50">
    <!-- Desktop Inset Sidebar (shadcn-vue sidebar-07 inspired) -->
    <aside
      class="sticky top-0 hidden h-screen w-[236px] shrink-0 flex-col justify-between border-r border-zinc-200/80 bg-[#FAFAFA] md:flex dark:border-zinc-800 dark:bg-[#09090B]"
      aria-label="主导航"
    >
      <div class="flex min-h-0 flex-1 flex-col">
        <!-- Brand Header -->
        <button
          type="button"
          class="flex h-14 w-full cursor-pointer items-center gap-2.5 border-b border-zinc-200/70 px-4 text-left transition-colors hover:bg-zinc-100/70 dark:border-zinc-800/80 dark:hover:bg-zinc-900/60"
          @click="router.push('/')"
        >
          <div
            class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-zinc-900 text-white shadow-[0_1px_2px_rgba(0,0,0,0.12)] dark:bg-zinc-100 dark:text-zinc-900"
          >
            <ShieldPlus class="h-4 w-4" aria-hidden="true" />
          </div>
          <div class="min-w-0">
            <div class="truncate text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
              MedGuard
            </div>
            <div class="truncate text-[11px] text-zinc-500 dark:text-zinc-400">
              家庭用药安全
            </div>
          </div>
        </button>

        <!-- Primary Navigation -->
        <nav class="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          <RouterLink
            v-for="item in navItems"
            :key="item.path"
            :to="item.path"
            data-ui-target
            :class="[
              'group flex items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors duration-150',
              isActive(item.path)
                ? 'bg-zinc-900 font-medium text-white shadow-[0_1px_2px_rgba(0,0,0,0.06)] dark:bg-zinc-100 dark:text-zinc-950'
                : 'font-normal text-zinc-600 hover:bg-zinc-200/60 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
            ]"
          >
            <component
              :is="item.icon"
              :class="[
                'h-4 w-4 shrink-0 transition-colors',
                isActive(item.path)
                  ? 'text-white dark:text-zinc-950'
                  : 'text-zinc-400 group-hover:text-zinc-700 dark:text-zinc-400 dark:group-hover:text-zinc-200',
              ]"
              aria-hidden="true"
            />
            <span class="truncate">{{ item.label }}</span>
          </RouterLink>
        </nav>
      </div>

      <!-- Quiet Minimalist Sidebar Footer + Settings Trigger -->
      <div class="space-y-2 border-t border-zinc-200/70 px-3 py-3 dark:border-zinc-800/80">
        <button
          type="button"
          class="flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2 text-sm text-zinc-600 transition-colors hover:bg-zinc-200/60 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-100"
          @click="settingsOpen = true"
        >
          <Settings class="h-4 w-4 shrink-0 text-zinc-400" aria-hidden="true" />
          <span class="truncate">偏好设置</span>
        </button>
        <div class="px-3 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
          MedGuard · 家庭用药安全
        </div>
      </div>
    </aside>

    <!-- Mobile Slide-Over Drawer Navigation -->
    <UiSheet
      v-model:open="mobileNavOpen"
      side="left"
      width="268px"
      title="MedGuard 导航菜单"
      :hide-header="true"
      :body-padding="false"
    >
      <div class="flex h-full flex-col justify-between bg-[#FAFAFA] dark:bg-[#09090B]">
        <div class="flex min-h-0 flex-1 flex-col">
          <div
            class="flex h-14 items-center justify-between border-b border-zinc-200/80 px-4 dark:border-zinc-800"
          >
            <button
              type="button"
              class="flex cursor-pointer items-center gap-2.5 text-left"
              @click="navigateFromDrawer('/')"
            >
              <div
                class="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-zinc-900 text-white dark:bg-zinc-100 dark:text-zinc-900"
              >
                <ShieldPlus class="h-4 w-4" aria-hidden="true" />
              </div>
              <div>
                <div class="text-sm font-semibold tracking-tight text-zinc-950 dark:text-zinc-50">
                  MedGuard
                </div>
                <div class="text-[11px] text-zinc-500 dark:text-zinc-400">
                  家庭用药安全
                </div>
              </div>
            </button>

            <button
              type="button"
              aria-label="关闭菜单"
              class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg text-zinc-500 hover:bg-zinc-200/60 hover:text-zinc-900 dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
              @click="mobileNavOpen = false"
            >
              <X class="h-4 w-4" />
            </button>
          </div>

          <nav class="flex-1 space-y-1 overflow-y-auto px-3 py-4">
            <RouterLink
              v-for="item in navItems"
              :key="item.path"
              :to="item.path"
              data-ui-target
              :class="[
                'flex items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm transition-colors',
                isActive(item.path)
                  ? 'bg-zinc-900 font-medium text-white dark:bg-zinc-100 dark:text-zinc-950'
                  : 'text-zinc-600 hover:bg-zinc-200/60 hover:text-zinc-950 dark:text-zinc-400 dark:hover:bg-zinc-900 dark:hover:text-zinc-100',
              ]"
              @click="mobileNavOpen = false"
            >
              <component :is="item.icon" class="h-4 w-4 shrink-0" aria-hidden="true" />
              <span>{{ item.label }}</span>
            </RouterLink>
          </nav>
        </div>

        <div class="space-y-2 border-t border-zinc-200/80 px-3 py-3 dark:border-zinc-800">
          <button
            type="button"
            class="flex w-full cursor-pointer items-center gap-2.5 rounded-lg px-3 py-2.5 text-sm text-zinc-700 transition-colors hover:bg-zinc-200/60 hover:text-zinc-950 dark:text-zinc-300 dark:hover:bg-zinc-900 dark:hover:text-zinc-50"
            @click="openSettingsFromDrawer"
          >
            <Settings class="h-4 w-4 shrink-0 text-zinc-400" aria-hidden="true" />
            <span>偏好设置</span>
          </button>
          <div class="px-3 text-[11px] font-medium text-zinc-500 dark:text-zinc-400">
            MedGuard · 家庭用药安全
          </div>
        </div>
      </div>
    </UiSheet>

    <!-- Right Main Shell -->
    <div class="flex min-w-0 flex-1 flex-col">
      <!-- Crisp 56px Sticky Top Header -->
      <header
        class="sticky top-0 z-30 flex h-14 shrink-0 items-center justify-between gap-2 border-b border-zinc-200/80 bg-white/85 px-2.5 backdrop-blur-md sm:gap-3 sm:px-4 md:px-7 dark:border-zinc-800 dark:bg-[#111113]/85"
      >
        <div class="flex min-w-0 flex-1 items-center gap-1.5 sm:gap-2.5">
          <button
            type="button"
            aria-label="打开导航菜单"
            class="inline-flex h-8 w-8 shrink-0 cursor-pointer items-center justify-center rounded-lg text-zinc-600 transition-colors hover:bg-zinc-100 hover:text-zinc-950 md:hidden dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
            @click="mobileNavOpen = true"
          >
            <Menu class="h-4.5 w-4.5" />
          </button>

          <h1 class="truncate text-sm font-semibold tracking-tight text-zinc-950 sm:text-base dark:text-zinc-50">
            {{ route.meta.title || 'MedGuard' }}
          </h1>
        </div>

        <div class="flex shrink-0 items-center gap-1.5 sm:gap-3">
          <!-- Command Palette Trigger (Desktop Pill + Mobile Icon) -->
          <button
            type="button"
            data-command-trigger
            aria-label="快捷搜索 (Ctrl+K)"
            class="hidden h-8 cursor-pointer items-center gap-2 rounded-lg border border-zinc-200/90 bg-zinc-50/90 px-2.5 text-xs text-zinc-500 transition-colors hover:border-zinc-300 hover:bg-zinc-100/80 hover:text-zinc-800 sm:inline-flex dark:border-zinc-800 dark:bg-zinc-900/80 dark:text-zinc-400 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-200"
            @click="commandOpen = true"
          >
            <Search class="h-3.5 w-3.5 shrink-0" />
            <span class="hidden lg:inline">搜索药品或页面...</span>
            <span class="lg:hidden">搜索</span>
            <kbd
              class="ml-0.5 rounded border border-zinc-200/90 bg-white px-1 py-0.5 font-mono text-[10px] leading-none text-zinc-500 dark:border-zinc-700 dark:bg-zinc-950 dark:text-zinc-400"
            >
              ⌘K
            </kbd>
          </button>

          <button
            type="button"
            data-command-trigger
            aria-label="打开快捷搜索"
            class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg text-zinc-500 transition-colors hover:bg-zinc-100 hover:text-zinc-900 sm:hidden dark:text-zinc-400 dark:hover:bg-zinc-800 dark:hover:text-zinc-100"
            @click="commandOpen = true"
          >
            <Search class="h-4 w-4" />
          </button>

          <!-- Whisper-Quiet Engine Latency Indicator -->
          <div
            v-if="preferences.showLatencyPill"
            class="hidden items-center gap-1.5 text-xs text-zinc-500 tabular-nums md:inline-flex dark:text-zinc-400"
            :title="latencyTooltip"
          >
            <span class="live-dot" aria-hidden="true" />
            <span>{{ latencyLabel }}</span>
          </div>

          <span
            v-if="preferences.showLatencyPill"
            class="hidden h-4 w-px bg-zinc-200 md:inline-block dark:bg-zinc-800"
            aria-hidden="true"
          />

          <!-- Compact Large-Font Mode Switch -->
          <UiSwitch
            v-model="largeMode"
            size="sm"
            aria-label="大字模式"
            class="rounded-lg border border-zinc-200/80 bg-zinc-50/80 px-2 py-1 dark:border-zinc-800 dark:bg-zinc-900/60"
          >
            <span class="text-xs font-medium text-zinc-700 dark:text-zinc-300">大字</span>
          </UiSwitch>

          <!-- Light / Dark Theme Icon Button -->
          <button
            type="button"
            :aria-label="isDark ? '切换到浅色模式' : '切换到深色模式'"
            :title="isDark ? '切换到浅色模式' : '切换到深色模式'"
            class="inline-flex h-8 w-8 cursor-pointer items-center justify-center rounded-lg border border-zinc-200/80 bg-white text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
            @click="toggleTheme"
          >
            <Sun v-if="isDark" class="h-4 w-4" />
            <Moon v-else class="h-4 w-4" />
          </button>

          <!-- Settings Drawer Trigger (Desktop / Wide Mobile; also in Sidebar & Mobile Drawer) -->
          <button
            type="button"
            data-settings-trigger
            aria-label="打开偏好设置"
            title="偏好设置"
            class="hidden h-8 w-8 cursor-pointer items-center justify-center rounded-lg border border-zinc-200/80 bg-white text-zinc-600 transition-colors hover:border-zinc-300 hover:bg-zinc-50 hover:text-zinc-950 min-[420px]:inline-flex dark:border-zinc-800 dark:bg-zinc-900 dark:text-zinc-300 dark:hover:border-zinc-700 dark:hover:bg-zinc-800 dark:hover:text-zinc-50"
            @click="settingsOpen = true"
          >
            <Settings class="h-4 w-4" />
          </button>
        </div>
      </header>

      <!-- Main Route View Canvas -->
      <main
        class="flex-1 px-4 pt-5 pb-[calc(4.75rem+env(safe-area-inset-bottom,0px))] sm:px-6 md:px-8 md:py-7"
      >
        <div class="mx-auto w-full max-w-[1280px]">
          <RouterView v-slot="{ Component }">
            <Transition name="page-fade" mode="out-in">
              <component :is="Component" />
            </Transition>
          </RouterView>
        </div>
      </main>
    </div>

    <!-- Mobile Frosted iOS-Style Bottom 5-Tab Bar -->
    <nav
      class="fixed inset-x-0 bottom-0 z-40 border-t border-zinc-200/80 bg-white/90 pb-[env(safe-area-inset-bottom,0px)] backdrop-blur-lg md:hidden dark:border-zinc-800 dark:bg-[#111113]/90"
      aria-label="底部导航"
    >
      <div class="grid h-14 grid-cols-5">
        <RouterLink
          v-for="tab in mobileTabs"
          :key="tab.path"
          :to="tab.path"
          data-ui-target
          class="relative flex flex-col items-center justify-center gap-0.5 text-[11px] transition-colors"
          :class="
            isActive(tab.path)
              ? 'font-semibold text-zinc-950 dark:text-zinc-50'
              : 'font-medium text-zinc-500 hover:text-zinc-700 dark:text-zinc-400 dark:hover:text-zinc-300'
          "
        >
          <span
            v-if="isActive(tab.path)"
            class="absolute top-0 h-0.5 w-6 rounded-full bg-zinc-900 dark:bg-zinc-100"
            aria-hidden="true"
          />
          <component :is="tab.icon" class="h-4.5 w-4.5" aria-hidden="true" />
          <span>{{ tab.label }}</span>
        </RouterLink>
      </div>
    </nav>

    <!-- Global Command Palette (⌘K / Ctrl+K) -->
    <CommandPalette v-model:open="commandOpen" @open-settings="settingsOpen = true" />

    <!-- Global Preferences Drawer -->
    <SettingsSheet v-model:open="settingsOpen" />

    <!-- Global Sonner Toast Container -->
    <Toaster position="top-center" rich-colors :theme="isDark ? 'dark' : 'light'" />
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { Toaster } from 'vue-sonner'
import {
  LayoutDashboard,
  Menu,
  Moon,
  Package,
  Search,
  Settings,
  ShieldAlert,
  ShieldPlus,
  Stethoscope,
  Sun,
  Users,
  X,
} from 'lucide-vue-next'
import { lastApiLatencyMs } from '@/api'
import { usePreferences } from '@/composables/usePreferences'
import CommandPalette from '@/components/CommandPalette.vue'
import SettingsSheet from '@/components/SettingsSheet.vue'
import UiSheet from '@/components/ui/UiSheet.vue'
import UiSwitch from '@/components/ui/UiSwitch.vue'

const route = useRoute()
const router = useRouter()

const mobileNavOpen = ref(false)
const commandOpen = ref(false)
const settingsOpen = ref(false)

const { preferences, isDark, largeMode, toggleThemeQuick, syncDocumentClasses } = usePreferences()

watch(
  () => route.path,
  () => {
    mobileNavOpen.value = false
  },
)

function toggleTheme() {
  toggleThemeQuick()
}

function openSettingsFromDrawer() {
  mobileNavOpen.value = false
  settingsOpen.value = true
}

function isActive(path) {
  return route.path === path
}

function navigateFromDrawer(path) {
  mobileNavOpen.value = false
  router.push(path)
}

const formattedLatency = computed(() => {
  if (lastApiLatencyMs.value === null || lastApiLatencyMs.value === undefined) return ''
  return `${Number(lastApiLatencyMs.value).toFixed(1)}ms`
})

const latencyLabel = computed(() =>
  formattedLatency.value ? `引擎 ${formattedLatency.value}` : '引擎在线',
)

const latencyTooltip = computed(() =>
  formattedLatency.value
    ? `四阶确定性规则引擎最近一次响应耗时 ${formattedLatency.value}`
    : '后端确定性规则引擎运行正常',
)

const navItems = [
  { path: '/', label: '药箱总览看板', icon: LayoutDashboard },
  { path: '/inventory', label: '药箱库存与入库', icon: Package },
  { path: '/conflict', label: '多药冲突检测', icon: ShieldAlert },
  { path: '/symptom', label: '按症状找可用药', icon: Stethoscope },
  { path: '/members', label: '家庭成员档案', icon: Users },
]

const mobileTabs = [
  { path: '/', label: '看板', icon: LayoutDashboard },
  { path: '/inventory', label: '药箱', icon: Package },
  { path: '/conflict', label: '冲突', icon: ShieldAlert },
  { path: '/symptom', label: '找药', icon: Stethoscope },
  { path: '/members', label: '成员', icon: Users },
]

function onGlobalKeydown(event) {
  if (event.defaultPrevented) return
  if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
    if (!commandOpen.value && typeof document !== 'undefined' && document.querySelector('[role="dialog"]')) {
      return
    }
    event.preventDefault()
    commandOpen.value = !commandOpen.value
  }
}

onMounted(() => {
  syncDocumentClasses()
  if (typeof window !== 'undefined') {
    window.addEventListener('keydown', onGlobalKeydown)
  }
})

onBeforeUnmount(() => {
  if (typeof window !== 'undefined') {
    window.removeEventListener('keydown', onGlobalKeydown)
  }
})
</script>
