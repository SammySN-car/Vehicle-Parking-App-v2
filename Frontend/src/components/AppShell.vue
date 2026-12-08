<script setup>
import { computed, ref } from 'vue'
import { useRoute } from 'vue-router'
import { session } from '@/session'

defineProps({
  eyebrow: { type: String, default: '' },
  title: { type: String, required: true },
  lead: { type: String, default: '' },
})

const route = useRoute()
const role = session().role || 'user'
const open = ref(false)

const links = computed(() =>
  role === 'admin'
    ? [
        { to: '/admin/home', label: 'Lots' },
        { to: '/admin/users', label: 'Users' },
        { to: '/admin/search', label: 'Search' },
        { to: '/admin/summary', label: 'Summary' },
      ]
    : [
        { to: '/user/home', label: 'Park' },
        { to: '/user/summary', label: 'My summary' },
      ],
)
const isActive = (to) => route.path === to || (to === '/admin/home' && /^\/admin\/(edit_lot|delete_lot|add_lot|spot)/.test(route.path))
</script>

<template>
  <div class="shell">
    <header class="bar">
      <router-link :to="links[0].to" class="brand" aria-label="Vehicle Parking home">
        <span class="sign" aria-hidden="true">P</span>
        <span class="brand-name">Vehicle Parking</span>
      </router-link>
      <button class="menu" type="button" :aria-expanded="open" aria-controls="primary-nav" @click="open = !open">
        {{ open ? 'Close' : 'Menu' }}
      </button>
      <nav id="primary-nav" class="nav" :class="{ open }" aria-label="Main">
        <router-link v-for="link in links" :key="link.to" :to="link.to" class="nav-link"
          :class="{ active: isActive(link.to) }" :aria-current="isActive(link.to) ? 'page' : undefined"
          @click="open = false">{{ link.label }}</router-link>
        <span class="nav-gap" />
        <router-link :to="`/${role}/edit_profile`" class="nav-link" :class="{ active: route.path.endsWith('edit_profile') }"
          @click="open = false">Profile</router-link>
        <router-link to="/logout" class="nav-link">Log out</router-link>
        <span class="role">{{ role === 'admin' ? 'Admin' : 'Driver' }}</span>
      </nav>
    </header>
    <main class="main">
      <div class="head">
        <div>
          <p v-if="eyebrow" class="eyebrow">{{ eyebrow }}</p>
          <h1 class="page-title">{{ title }}</h1>
          <p v-if="lead" class="page-lead">{{ lead }}</p>
        </div>
        <div class="head-actions"><slot name="actions" /></div>
      </div>
      <slot />
    </main>
  </div>
</template>

<style scoped>
.shell { min-height: 100vh; display: grid; grid-template-columns: 232px 1fr; }
.bar {
  background: var(--tarmac); color: #fff;
  padding: 20px 14px; position: sticky; top: 0; height: 100vh;
  display: flex; flex-direction: column; gap: 24px;
  /* the kerb: a painted yellow edge */
  box-shadow: inset -4px 0 0 var(--paint);
}
.brand { display: flex; align-items: center; gap: 10px; color: #fff; text-decoration: none; padding: 0 6px; }
.sign {
  width: 34px; height: 34px; border-radius: 6px; background: var(--sign);
  display: grid; place-items: center; font-family: var(--display); font-weight: 700; font-size: 24px;
  border: 2px solid #fff;
}
.brand-name { font-family: var(--display); font-weight: 600; font-size: 20px; text-transform: uppercase; letter-spacing: .03em; }
.menu { display: none; }
.nav { display: flex; flex-direction: column; gap: 2px; flex: 1; }
.nav-gap { flex: 1; }
.nav-link {
  color: #c9d0d7; text-decoration: none; font-weight: 500;
  padding: 9px 12px; border-radius: 6px; border-left: 3px solid transparent;
}
.nav-link:hover { color: #fff; background: var(--tarmac-2); }
.nav-link.active { color: #fff; background: var(--tarmac-2); border-left-color: var(--paint); }
.role {
  margin: 10px 12px 0; font-family: var(--mono); font-size: 11px; letter-spacing: .08em;
  text-transform: uppercase; color: #8b96a1;
}
.main { padding: 32px clamp(16px, 4vw, 48px) 56px; max-width: 1180px; width: 100%; min-width: 0; }
.head { display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px; margin-bottom: 24px; }
.head-actions { display: flex; gap: 8px; flex-wrap: wrap; }

@media (max-width: 820px) {
  .shell { grid-template-columns: 1fr; }
  .bar {
    position: sticky; height: auto; flex-direction: row; flex-wrap: wrap; align-items: center;
    justify-content: space-between; padding: 12px 16px; gap: 8px; z-index: 5;
    box-shadow: inset 0 -4px 0 var(--paint);
  }
  .menu {
    display: inline-flex; background: transparent; color: #fff; border: 1px solid #4a535d;
    border-radius: 6px; padding: 6px 12px; cursor: pointer;
  }
  .nav { display: none; flex-basis: 100%; padding-bottom: 8px; }
  .nav.open { display: flex; }
  .nav-gap { display: none; }
  .main { padding-top: 24px; }
}
</style>
