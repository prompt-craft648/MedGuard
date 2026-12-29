import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: () => import('../views/DashboardView.vue'),
    meta: { title: '药箱总览看板', subtitle: '实时效期监控与家庭安全态势' },
  },
  {
    path: '/inventory',
    name: 'Inventory',
    component: () => import('../views/InventoryView.vue'),
    meta: { title: '药箱库存与扫码入库', subtitle: '条码识别、OCR 建档与效期追踪' },
  },
  {
    path: '/conflict',
    name: 'Conflict',
    component: () => import('../views/ConflictCheckView.vue'),
    meta: { title: '多药冲突安全检测', subtitle: '四阶确定性规则引擎实时校验' },
  },
  {
    path: '/symptom',
    name: 'Symptom',
    component: () => import('../views/SymptomSearchView.vue'),
    meta: { title: '按症状找可用药', subtitle: '智能同义词匹配与禁忌自动拦截' },
  },
  {
    path: '/members',
    name: 'Members',
    component: () => import('../views/MembersView.vue'),
    meta: { title: '家庭成员健康档案', subtitle: '过敏史、慢病史与特殊人群规则关联' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior(to, from, savedPosition) {
    if (savedPosition) return savedPosition
    if (to.path === from.path) return false
    if (to.query.highlight || to.query.spotlight || to.query.item_id || to.query.log_meds) {
      return false
    }
    return { top: 0, behavior: 'smooth' }
  },
})

router.afterEach((to) => {
  if (typeof document !== 'undefined' && to.meta?.title) {
    document.title = `${to.meta.title} · 家庭智能药箱`
  }
})

export default router
