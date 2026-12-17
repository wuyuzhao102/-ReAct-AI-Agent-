import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user'

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: { public: true, title: '登录' },
  },
  {
    path: '/',
    component: () => import('../components/AppShell.vue'),
    redirect: '/courseware',
    children: [
      {
        path: 'courseware',
        name: 'courseware',
        component: () => import('../views/CoursewareView.vue'),
        meta: { title: '课件管理' },
      },
      {
        path: 'chat',
        name: 'chat',
        component: () => import('../views/ChatView.vue'),
        meta: { title: 'AI 对话' },
      },
      {
        path: 'archive',
        name: 'archive',
        component: () => import('../views/ArchiveView.vue'),
        meta: { title: '学习档案' },
      },
      {
        path: 'graph',
        name: 'graph',
        component: () => import('../views/GraphView.vue'),
        meta: { title: '知识图谱' },
      },
    ],
  },
  {
    path: '/:pathMatch(.*)*',
    redirect: '/courseware',
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach((to) => {
  const userStore = useUserStore()
  if (!to.meta.public && !userStore.isLoggedIn) {
    return { name: 'login', query: { redirect: to.fullPath } }
  }
  if (to.name === 'login' && userStore.isLoggedIn) {
    return { name: 'courseware' }
  }
  return true
})

router.afterEach((to) => {
  const title = to.meta.title ? `${to.meta.title} · CourseMate` : 'CourseMate · 校园课程学习助手'
  document.title = title
})

export default router
