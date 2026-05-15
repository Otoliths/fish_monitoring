import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/dashboard' },
    {
      path: '/dashboard',
      name: 'dashboard',
      component: () => import('../views/Dashboard.vue'),
      meta: { title: '实时监控大屏', icon: 'Monitor' },
    },
    {
      path: '/data-access',
      name: 'data-access',
      component: () => import('../views/data-access/index.vue'),
      meta: { title: '数据接入', icon: 'Connection' },
    },
    {
      path: '/algorithm-repository',
      name: 'algorithm-repo',
      component: () => import('../views/algorithm-repository/index.vue'),
      meta: { title: '算法仓库', icon: 'Box' },
    },
    {
      path: '/alarms',
      name: 'alarms',
      component: () => import('../views/Alarms.vue'),
      meta: { title: '告警中心', icon: 'Bell' },
    },
    {
      path: '/system',
      name: 'system',
      component: () => import('../views/SystemMonitor.vue'),
      meta: { title: '系统监控', icon: 'Odometer' },
    },
  ],
})

export default router
