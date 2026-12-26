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

http.interceptors.response.use(
  (response) => {
    captureProcessTime(response?.headers)
    return response
  },
  (error) => {
    captureProcessTime(error?.response?.headers)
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
  list: (q = '') => http.get('/medicines', { params: q ? { q } : {} }).then((r) => r.data),
  get: (id) => http.get(`/medicines/${id}`).then((r) => r.data),
  scanBarcode: (barcode) => http.get('/medicines/scan', { params: { barcode } }).then((r) => r.data),
  ocrExtract: (formData) =>
    http.post('/medicines/ocr', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }).then((r) => r.data),
}

export const inventoryApi = {
  list: (params = {}) => http.get('/inventory', { params }).then((r) => r.data),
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
