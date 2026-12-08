import { createRouter, createWebHistory } from 'vue-router'
import { homeFor, session } from '@/session'

import Login from '@/components/login.vue'
import Register from '@/components/register.vue'
import logout from '@/components/logout.vue'

// Signed-in screens load on demand so the sign-in page stays small.
const admin = (load) => ({ component: load, meta: { role: 'admin' } })
const user = (load) => ({ component: load, meta: { role: 'user' } })

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', name: 'login', component: Login, meta: { guest: true } },
    { path: '/register', name: 'register', component: Register, meta: { guest: true } },
    { path: '/logout', name: 'logout', component: logout },

    { path: '/admin/home', name: 'admin_home', ...admin(() => import('@/components/admin_dashboard.vue')) },
    { path: '/admin/add_lot', name: 'admin_add_lot', ...admin(() => import('@/components/Add_parking_lot.vue')) },
    { path: '/admin/search', name: 'admin_search', ...admin(() => import('@/components/admin_search.vue')) },
    { path: '/admin/spot/:spot_id', name: 'admin_spot', ...admin(() => import('@/components/Admin_spot.vue')) },
    { path: '/admin/summary', name: 'admin_summary', ...admin(() => import('@/components/admin_summary.vue')) },
    { path: '/admin/users', name: 'admin_users', ...admin(() => import('@/components/admin_user.vue')) },
    { path: '/admin/delete_lot/:lot_id', name: 'admin_delete', ...admin(() => import('@/components/delete_lot.vue')) },
    { path: '/admin/edit_lot/:lot_id', name: 'admin_edit', ...admin(() => import('@/components/Edit_parking_lot.vue')) },

    { path: '/user/home', name: 'user_home', ...user(() => import('@/components/user_dashboard.vue')) },
    { path: '/user/book/:lot_id', name: 'user_book', ...user(() => import('@/components/user_book.vue')) },
    { path: '/user/release/:reservation_id', name: 'user_release', ...user(() => import('@/components/user_release.vue')) },
    { path: '/user/summary', name: 'user_summary', ...user(() => import('@/components/user_summary.vue')) },
    { path: '/user/export_csv', name: 'user_export', ...user(() => import('@/components/UserExportcsv.vue')) },

    {
      path: '/:role(admin|user)/edit_profile',
      name: 'edit_profile',
      component: () => import('@/components/edit_profile.vue'),
      meta: { signedIn: true },
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
  ],
})

router.beforeEach((to) => {
  const { token, role } = session()
  if (to.meta.guest) return token ? homeFor(role) : true
  if (to.meta.role || to.meta.signedIn) {
    if (!token) return { name: 'login', query: { next: to.fullPath } }
    if (to.meta.role && to.meta.role !== role) return homeFor(role)
    if (to.name === 'edit_profile' && to.params.role !== role) return `/${role}/edit_profile`
  }
  return true
})

export default router
