import axios from 'axios'
import { ref } from 'vue'

export const lastApiLatencyMs = ref(null)

const http = axios.create({
  baseURL: '/api',
  timeout: 10000,
})

function captureProcessTime(headers) {
  if (!headers) return
  const raw =
    typeof headers.get === 'function'
      ? headers.get('x-process-time-ms')
      : headers['x-process-time-ms'] ?? headers['X-Process-Time-Ms']
  if (raw === undefined || raw === null || raw === '') return
  const parsed = Number.parseFloat(String(raw))
  if (Number.isFinite(parsed) && parsed >= 0) {
    lastApiLatencyMs.value = Math.round(parsed * 10) / 10
  }
}

const HTTP_STATUS_MESSAGES = {
  400: '请求参数有误，请检查后重试',
  401: '身份验证已失效，请重新登录',
  403: '没有权限执行该操作',
  404: '请求的记录不存在或已被删除',
  409: '数据状态冲突，请刷新后重试',
  413: '上传内容过大，请压缩图片后重试',
  422: '提交的数据校验未通过，请检查输入项',
  429: '请求过于频繁，请稍后再试',
  500: '服务端处理异常，请稍后重试',
  502: '后端服务暂不可用，请稍后重试',
  503: '服务暂时繁忙，请稍后重试',
  504: '服务响应超时，请稍后重试',
}

function formatPydanticDetailList(items) {
  const parts = items
    .map((entry) => {
      if (typeof entry === 'string') return entry.trim()
      if (!entry || typeof entry !== 'object') return ''
      const rawMsg = typeof entry.msg === 'string' ? entry.msg : entry.message || ''
      const cleanMsg = String(rawMsg).replace(/^Value error,\s*/i, '').trim()
      if (!cleanMsg) return ''

      if (Array.isArray(entry.loc) && entry.loc.length > 0) {
        const field = entry.loc
          .filter((seg) => !['body', 'query', 'path', 'header'].includes(String(seg)))
          .map((seg) => String(seg))
          .join('.')
        return field ? `${field}: ${cleanMsg}` : cleanMsg
      }
      return cleanMsg
    })
    .filter(Boolean)

  return parts.length ? parts.join('；') : null
}

function resolveApiErrorMessage(err) {
  if (!err) return null
  if (typeof err === 'string') return err.trim() || null

  if (
    axios.isCancel(err) ||
    err.code === 'ERR_CANCELED' ||
    err.name === 'CanceledError' ||
    err.name === 'AbortError'
  ) {
    return '请求已取消'
  }

  const data = err?.response?.data
  if (data && typeof data === 'object') {
    const { detail, message, error } = data
    if (typeof detail === 'string' && detail.trim()) {
      return detail.trim()
    }
    if (Array.isArray(detail)) {
      const formatted = formatPydanticDetailList(detail)
      if (formatted) return formatted
    }
    if (detail && typeof detail === 'object') {
      const nested = detail.message || detail.msg || detail.error
      if (typeof nested === 'string' && nested.trim()) return nested.trim()
    }
    if (typeof message === 'string' && message.trim()) return message.trim()
    if (typeof error === 'string' && error.trim()) return error.trim()
  } else if (typeof data === 'string' && data.trim() && data.trim().length < 240) {
    return data.trim()
  }

  if (err.code === 'ECONNABORTED' || /timeout/i.test(String(err.message || ''))) {
    return '请求超时，请检查网络连接或稍后重试'
  }

  if (!err.response && (err.code === 'ERR_NETWORK' || err.request)) {
    return '网络连接失败，请确认后端服务已启动'
  }

  const status = err?.response?.status
  if (status && HTTP_STATUS_MESSAGES[status]) {
    return HTTP_STATUS_MESSAGES[status]
  }
  if (typeof status === 'number' && status >= 500) {
    return '服务端处理异常，请稍后重试'
  }

  return null
}

/**
 * Normalize Axios / FastAPI / Pydantic 422 / network errors into a clean Chinese message.
 */
export function extractApiError(err, fallback = '请求失败，请稍后重试') {
  const resolved = resolveApiErrorMessage(err)
  if (resolved) return resolved
  if (
    typeof err?.userMessage === 'string' &&
    err.userMessage.trim() &&
    err.userMessage !== '请求失败，请稍后重试'
  ) {
    return err.userMessage.trim()
  }
  return fallback
}

http.interceptors.response.use(
  (response) => {
    captureProcessTime(response?.headers)
    return response
  },
  (error) => {
    captureProcessTime(error?.response?.headers)
    if (error && typeof error === 'object') {
      error.userMessage = extractApiError(error)
    }
    return Promise.reject(error)
  },
)

export const dashboardApi = {
  getSummary: () => http.get('/dashboard/summary').then((r) => r.data),
}

export const membersApi = {
  list: () => http.get('/members').then((r) => r.data),
  create: (data) => http.post('/members', data).then((r) => r.data),
  update: (id, data) => http.put(`/members/${id}`, data).then((r) => r.data),
  remove: (id) => http.delete(`/members/${id}`),
}

export const medicinesApi = {
  list: (q = '', config = {}) =>
    http
      .get('/medicines', {
        ...config,
        params: {
          ...(config?.params || {}),
          ...(q ? { q } : {}),
        },
      })
      .then((r) => r.data),
  get: (id) => http.get(`/medicines/${id}`).then((r) => r.data),
  scanBarcode: (barcode) => http.get('/medicines/scan', { params: { barcode } }).then((r) => r.data),
  ocrExtract: (formData, config = {}) =>
    http
      .post('/medicines/ocr', formData, {
        timeout: 30000,
        ...config,
        headers: {
          'Content-Type': 'multipart/form-data',
          ...(config?.headers || {}),
        },
      })
      .then((r) => r.data),
}

export const inventoryApi = {
  list: (params = {}, config = {}) =>
    http
      .get('/inventory', {
        ...config,
        params: {
          ...(config?.params || {}),
          ...(params || {}),
        },
      })
      .then((r) => r.data),
  create: (data) => http.post('/inventory', data).then((r) => r.data),
  update: (id, data) => http.put(`/inventory/${id}`, data).then((r) => r.data),
  remove: (id) => http.delete(`/inventory/${id}`),
  consume: (id) => http.post(`/inventory/${id}/consume`).then((r) => r.data),
  batchClearExpired: () => http.post('/inventory/batch-clear-expired').then((r) => r.data),
}

export const safetyApi = {
  checkConflict: (memberId, inventoryItemIds) =>
    http.post('/safety/check-conflict', {
      member_id: memberId || null,
      inventory_item_ids: inventoryItemIds,
    }).then((r) => r.data),
  recommendBySymptom: (symptom, memberId) =>
    http.get('/safety/recommend', {
      params: { symptom, ...(memberId ? { member_id: memberId } : {}) },
    }).then((r) => r.data),
  listLogs: (limit = 10) =>
    http.get('/safety/logs', { params: { limit } }).then((r) => r.data),
  listDdiRules: () => http.get('/safety/ddi-rules').then((r) => r.data),
  deleteLog: (id) => http.delete(`/safety/logs/${id}`),
  clearLogs: () => http.delete('/safety/logs').then((r) => r.data),
}

export default http
