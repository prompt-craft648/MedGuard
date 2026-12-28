/**
 * Safe browser localStorage helpers with SSR/window guards and try/catch
 * protection for restricted or quota-exceeded storage contexts.
 */

function getStorage() {
  if (typeof window === 'undefined') return null
  try {
    return window.localStorage ?? null
  } catch {
    return null
  }
}

/**
 * Read a string value from localStorage, returning `fallback` when unavailable
 * or when the key does not exist.
 */
export function readStorage(key, fallback = null) {
  const storage = getStorage()
  if (!storage) return fallback
  try {
    const value = storage.getItem(key)
    return value === null ? fallback : value
  } catch {
    return fallback
  }
}

/**
 * Write a value to localStorage, or remove the key when `value` is null/undefined.
 */
export function writeStorage(key, value) {
  const storage = getStorage()
  if (!storage) return false
  try {
    if (value === null || value === undefined) {
      storage.removeItem(key)
    } else {
      storage.setItem(key, String(value))
    }
    return true
  } catch {
    return false
  }
}
