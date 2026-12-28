/**
 * Shared inventory expiry formatting & visual metadata helpers.
 * Single source of truth across Dashboard, Inventory, Conflict Check, and Symptom Search.
 */

const MS_PER_DAY = 86_400_000

function clamp(num, min, max) {
  return Math.min(max, Math.max(min, num))
}

function computeDaysLeftFromDate(expiryDate) {
  if (!expiryDate) return null
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(expiryDate).trim())
  if (!match) return null
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  const targetUtc = Date.UTC(year, month - 1, day)
  if (!Number.isFinite(targetUtc)) return null

  const now = new Date()
  const todayUtc = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  return Math.round((targetUtc - todayUtc) / MS_PER_DAY)
}

function normalizeDaysLeft(rawDays, expiryDate) {
  if (rawDays !== null && rawDays !== undefined && rawDays !== '') {
    const parsed = Number(rawDays)
    if (Number.isFinite(parsed)) return Math.trunc(parsed)
  }
  return computeDaysLeftFromDate(expiryDate)
}

function resolveStatus(item, daysLeft) {
  const raw = item?.status ? String(item.status).toUpperCase() : ''
  if (raw === 'USED_UP' || raw === 'EXPIRED' || raw === 'EXPIRING' || raw === 'NORMAL') {
    return raw
  }
  if (item && item.quantity !== undefined && item.quantity !== null && Number(item.quantity) <= 0) {
    return 'USED_UP'
  }
  if (typeof daysLeft === 'number' && Number.isFinite(daysLeft)) {
    if (daysLeft <= 0) return 'EXPIRED'
    if (daysLeft <= 30) return 'EXPIRING'
  }
  return 'NORMAL'
}

/**
 * Format human-readable Chinese expiry status text.
 */
export function formatDaysLeftText(daysLeft, status) {
  const normalizedStatus = status ? String(status).toUpperCase() : ''
  const parsed =
    daysLeft !== null && daysLeft !== undefined && daysLeft !== '' ? Number(daysLeft) : Number.NaN
  const hasFiniteDays = Number.isFinite(parsed)
  const days = hasFiniteDays ? Math.trunc(parsed) : null

  if (normalizedStatus === 'USED_UP') {
    return '已用完'
  }

  if (normalizedStatus === 'EXPIRED' || (!normalizedStatus && hasFiniteDays && days <= 0)) {
    if (!hasFiniteDays) return '已过期'
    return days === 0 ? '今日到期' : `已过期 ${Math.abs(days)} 天`
  }

  if (normalizedStatus === 'EXPIRING') {
    if (!hasFiniteDays) return '临期预警'
    return days <= 0 ? '今日到期' : `临期剩 ${days} 天`
  }

  if (!hasFiniteDays) return '正常'
  if (days <= 0) return '今日到期'
  return `正常 · 剩 ${days} 天`
}

function formatShortLabel(daysLeft, status) {
  const hasFiniteDays = typeof daysLeft === 'number' && Number.isFinite(daysLeft)

  if (status === 'USED_UP') return '已用完'
  if (status === 'EXPIRED') {
    if (!hasFiniteDays) return '已过期'
    return daysLeft === 0 ? '今日到期' : `过期 ${Math.abs(daysLeft)} 天`
  }
  if (status === 'EXPIRING') {
    if (!hasFiniteDays) return '临期'
    return daysLeft <= 0 ? '今日到期' : `剩 ${daysLeft} 天`
  }
  if (!hasFiniteDays) return '正常'
  return daysLeft <= 0 ? '今日到期' : `剩 ${daysLeft} 天`
}

/**
 * Compute normalized expiry status, copy, badge variant, tone, and progress bar styling
 * for an inventory item (`{ status, days_left, expiry_date, quantity }`).
 */
export function getExpiryMeta(item) {
  const daysLeft = normalizeDaysLeft(item?.days_left, item?.expiry_date)
  const status = resolveStatus(item, daysLeft)
  const label = formatDaysLeftText(daysLeft, status)
  const shortLabel = formatShortLabel(daysLeft, status)

  if (status === 'USED_UP') {
    return {
      status,
      daysLeft,
      label,
      shortLabel,
      tone: 'zinc',
      badgeVariant: 'neutral',
      progressPct: 0,
      barClass: 'bg-zinc-300 dark:bg-zinc-700',
    }
  }

  if (status === 'EXPIRED') {
    return {
      status,
      daysLeft,
      label,
      shortLabel,
      tone: 'rose',
      badgeVariant: 'danger',
      progressPct: 100,
      barClass: 'bg-rose-500',
    }
  }

  if (status === 'EXPIRING') {
    const safeDays = typeof daysLeft === 'number' && Number.isFinite(daysLeft) ? daysLeft : 15
    const progressPct = clamp(Math.round((Math.max(safeDays, 1) / 90) * 100), 12, 35)
    return {
      status,
      daysLeft,
      label,
      shortLabel,
      tone: 'amber',
      badgeVariant: 'warning',
      progressPct,
      barClass: 'bg-amber-500',
    }
  }

  const safeDays = typeof daysLeft === 'number' && Number.isFinite(daysLeft) ? daysLeft : 180
  const progressPct = clamp(Math.round((Math.max(safeDays, 1) / 365) * 100), 36, 100)
  return {
    status,
    daysLeft,
    label,
    shortLabel,
    tone: 'emerald',
    badgeVariant: 'safe',
    progressPct,
    barClass: 'bg-emerald-500',
  }
}
