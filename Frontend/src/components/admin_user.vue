<script setup>
import { computed, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import AppShell from './AppShell.vue'
import UserTable from './UserTable.vue'

const users = ref([])
const error = ref('')
const loading = ref(true)
const filter = ref('')

onMounted(async () => {
  try {
    const { data } = await api.get('/admin/users')
    users.value = data.users
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
})

const shown = computed(() => {
  const q = filter.value.trim().toLowerCase()
  if (!q) return users.value
  return users.value.filter((u) => [u.full_name, u.email_id, u.address, String(u.pincode)].some((v) => v?.toLowerCase().includes(q)))
})
</script>

<template>
  <AppShell eyebrow="Admin" title="Users" :lead="loading ? '' : `${users.length} registered ${users.length === 1 ? 'driver' : 'drivers'}.`">
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <div class="panel">
      <label v-if="users.length" class="field filter">
        <span class="field-label">Filter</span>
        <input v-model="filter" class="input" type="search" placeholder="Name, email, address or pincode" />
      </label>
      <p v-if="loading" class="muted">Loading users…</p>
      <UserTable v-else-if="shown.length" :users="shown" />
      <div v-else-if="!error" class="empty">
        <strong>{{ users.length ? 'No users match that filter' : 'No one has registered yet' }}</strong>
      </div>
    </div>
  </AppShell>
</template>

<style scoped>
.filter { max-width: 360px; margin-bottom: 12px; }
</style>
