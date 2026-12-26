import { createRouter, createWebHistory } from 'vue-router'
import DashboardView from '../views/DashboardView.vue'
import InventoryView from '../views/InventoryView.vue'
import MembersView from '../views/MembersView.vue'
import ConflictCheckView from '../views/ConflictCheckView.vue'
import SymptomSearchView from '../views/SymptomSearchView.vue'

const routes = [
  {
    path: '/',
    name: 'Dashboard',
    component: DashboardView,
    meta: { title: '药箱总览看板', subtitle: '实时效期监控与家庭安全态势' },
  },
  {
    path: '/inventory',
    name: 'Inventory',
    component: InventoryView,
    meta: { title: '药箱库存与扫码入库', subtitle: '条码识别、OCR 建档与效期追踪' },
  },
  {
    path: '/conflict',
    name: 'Conflict',
    component: ConflictCheckView,
    meta: { title: '多药冲突安全检测', subtitle: '四阶确定性规则引擎实时校验' },
  },
  {
    path: '/symptom',
    name: 'Symptom',
    component: SymptomSearchView,
    meta: { title: '按症状找可用药', subtitle: '智能同义词匹配与禁忌自动拦截' },
  },
  {
    path: '/members',
    name: 'Members',
    component: MembersView,
    meta: { title: '家庭成员健康档案', subtitle: '过敏史、慢病史与特殊人群规则关联' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior() {
    return { top: 0, behavior: 'smooth' }
  },
})

router.afterEach((to) => {
  if (typeof document !== 'undefined' && to.meta?.title) {
    document.title = `${to.meta.title} · 家庭智能药箱`
  }
})

export default router
