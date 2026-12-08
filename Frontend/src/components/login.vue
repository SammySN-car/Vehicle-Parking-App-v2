<script setup>
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import { homeFor, saveSession } from '@/session'
import AuthLayout from './AuthLayout.vue'

const form = ref({ email_id: '', password: '' })
const error = ref('')
const busy = ref(false)
const route = useRoute()
const router = useRouter()

const login = async () => {
  error.value = ''
  busy.value = true
  try {
    const { data } = await api.post('/', form.value)
    saveSession(data)
    const next = typeof route.query.next === 'string' && route.query.next.startsWith(`/${data.role}/`) ? route.query.next : null
    router.push(next || homeFor(data.role))
  } catch (err) {
    error.value = err.response?.status === 401 ? 'That email and password do not match an account.' : errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AuthLayout title="Sign in" lead="Book a spot, or manage your lots.">
    <p v-if="route.query.expired" class="notice">Your session ended. Sign in again to continue.</p>
    <p v-if="route.query.registered" class="notice notice-ok">Account created. Sign in with your new password.</p>
    <form @submit.prevent="login" novalidate>
      <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
      <label class="field">
        <span class="field-label">Email</span>
        <input v-model.trim="form.email_id" class="input" type="email" autocomplete="email" required />
      </label>
      <label class="field">
        <span class="field-label">Password</span>
        <input v-model="form.password" class="input" type="password" autocomplete="current-password" required />
      </label>
      <button type="submit" class="btn btn-primary btn-block submit" :disabled="busy || !form.email_id || !form.password">
        {{ busy ? 'Signing in…' : 'Sign in' }}
      </button>
    </form>
    <p class="switch">New here? <router-link to="/register">Create an account</router-link></p>
  </AuthLayout>
</template>

<style scoped>
.notice { margin-top: 20px; }
form .notice { margin: 0 0 14px; }
.submit { margin-top: 20px; }
.switch { margin-top: 20px; color: var(--muted); }
</style>
