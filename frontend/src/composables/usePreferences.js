import { computed, reactive, ref, watch } from 'vue'
import { readStorage, writeStorage } from '@/lib/storage'

const PREFS_STORAGE_KEY = 'medguard.prefs.v1'
const LEGACY_THEME_KEY = 'medguard.theme'
const LEGACY_LARGE_KEY = 'medguard.large'
const LEGACY_VIEW_KEY = 'medguard.inventory.view'

export const DEFAULT_PREFERENCES = Object.freeze({
  themeMode: 'light', // 'light' | 'dark' | 'system'
  fontScale: 'normal', // 'normal' | 'large' | 'xlarge'
  spotlightEnabled: true,
  reduceMotion: false,
  inventoryView: 'card', // 'card' | 'table'
  showDosageOnCards: true,
  showLatencyPill: true,
  defaultMemberId: null, // number | null
  defaultLocation: '客厅药箱',
  defaultAddMode: 'barcode', // 'barcode' | 'ocr' | 'manual'
})

const VALID_THEMES = new Set(['light', 'dark', 'system'])
const VALID_SCALES = new Set(['normal', 'large', 'xlarge'])
const VALID_VIEWS = new Set(['card', 'table'])
const VALID_ADD_MODES = new Set(['barcode', 'ocr', 'manual'])

function loadInitialPreferences() {
  const base = { ...DEFAULT_PREFERENCES }

  // Respect legacy individual keys first
  const legacyTheme = readStorage(LEGACY_THEME_KEY, null)
  if (VALID_THEMES.has(legacyTheme)) base.themeMode = legacyTheme

  const legacyLarge = readStorage(LEGACY_LARGE_KEY, null)
  if (legacyLarge === 'true') base.fontScale = 'large'

  const legacyView = readStorage(LEGACY_VIEW_KEY, null)
  if (VALID_VIEWS.has(legacyView)) base.inventoryView = legacyView

  // Merge structured preferences blob on top if present
  const raw = readStorage(PREFS_STORAGE_KEY, null)
  if (raw) {
    try {
      const parsed = JSON.parse(raw)
      if (parsed && typeof parsed === 'object') {
        if (VALID_THEMES.has(parsed.themeMode)) base.themeMode = parsed.themeMode
        if (VALID_SCALES.has(parsed.fontScale)) base.fontScale = parsed.fontScale
        if (typeof parsed.spotlightEnabled === 'boolean') base.spotlightEnabled = parsed.spotlightEnabled
        if (typeof parsed.reduceMotion === 'boolean') base.reduceMotion = parsed.reduceMotion
        if (VALID_VIEWS.has(parsed.inventoryView)) base.inventoryView = parsed.inventoryView
        if (typeof parsed.showDosageOnCards === 'boolean') base.showDosageOnCards = parsed.showDosageOnCards
        if (typeof parsed.showLatencyPill === 'boolean') base.showLatencyPill = parsed.showLatencyPill
        if (parsed.defaultMemberId === null || (Number.isInteger(parsed.defaultMemberId) && parsed.defaultMemberId > 0)) {
          base.defaultMemberId = parsed.defaultMemberId
        }
        if (typeof parsed.defaultLocation === 'string' && parsed.defaultLocation.trim()) {
          base.defaultLocation = parsed.defaultLocation.trim().slice(0, 32)
        }
        if (VALID_ADD_MODES.has(parsed.defaultAddMode)) base.defaultAddMode = parsed.defaultAddMode
      }
    } catch {
      // Ignore malformed stored JSON and fall back cleanly
    }
  }

  return base
}

const preferences = reactive(loadInitialPreferences())

const systemPrefersDark = ref(
  typeof window !== 'undefined' && typeof window.matchMedia === 'function'
    ? window.matchMedia('(prefers-color-scheme: dark)').matches
    : false,
)

let mediaQueryBound = false
function bindSystemThemeListener() {
  if (mediaQueryBound || typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return
  }
  mediaQueryBound = true
  const mq = window.matchMedia('(prefers-color-scheme: dark)')
  const onChange = (event) => {
    systemPrefersDark.value = !!event.matches
  }
  if (typeof mq.addEventListener === 'function') {
    mq.addEventListener('change', onChange)
  } else if (typeof mq.addListener === 'function') {
    mq.addListener(onChange)
  }
}

bindSystemThemeListener()

const isDark = computed(() => {
  if (preferences.themeMode === 'dark') return true
  if (preferences.themeMode === 'light') return false
  return systemPrefersDark.value
})

const largeMode = computed({
  get: () => preferences.fontScale === 'large' || preferences.fontScale === 'xlarge',
  set: (enabled) => {
    preferences.fontScale = enabled ? 'large' : 'normal'
  },
})

function syncDocumentClasses() {
  if (typeof document === 'undefined') return
  const root = document.documentElement
  root.classList.toggle('dark', isDark.value)
  root.classList.toggle('large-mode', preferences.fontScale === 'large' || preferences.fontScale === 'xlarge')
  root.classList.toggle('xlarge-mode', preferences.fontScale === 'xlarge')
  root.classList.toggle('reduce-motion', Boolean(preferences.reduceMotion))
}

function persistPreferences() {
  writeStorage(LEGACY_THEME_KEY, preferences.themeMode)
  writeStorage(LEGACY_LARGE_KEY, String(preferences.fontScale !== 'normal'))
  writeStorage(LEGACY_VIEW_KEY, preferences.inventoryView)
  writeStorage(
    PREFS_STORAGE_KEY,
    JSON.stringify({
      themeMode: preferences.themeMode,
      fontScale: preferences.fontScale,
      spotlightEnabled: preferences.spotlightEnabled,
      reduceMotion: preferences.reduceMotion,
      inventoryView: preferences.inventoryView,
      showDosageOnCards: preferences.showDosageOnCards,
      showLatencyPill: preferences.showLatencyPill,
      defaultMemberId: preferences.defaultMemberId,
      defaultLocation: preferences.defaultLocation,
      defaultAddMode: preferences.defaultAddMode,
    }),
  )
}

watch(
  [() => ({ ...preferences }), systemPrefersDark],
  () => {
    syncDocumentClasses()
    persistPreferences()
  },
  { immediate: true, deep: true },
)

function toggleThemeQuick() {
  preferences.themeMode = isDark.value ? 'light' : 'dark'
}

function resetPreferences() {
  Object.assign(preferences, { ...DEFAULT_PREFERENCES })
}

export function usePreferences() {
  return {
    preferences,
    isDark,
    largeMode,
    toggleThemeQuick,
    resetPreferences,
    syncDocumentClasses,
  }
}
