<script setup>
import { onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import { session } from '@/session'
import AppShell from './AppShell.vue'

const role = session().role
const form = ref({ full_name: '', address: '', pincode: '', password: '' })
const email = ref('')
const error = ref('')
const saved = ref(false)
const busy = ref(false)

onMounted(async () => {
  try {
    const { data } = await api.get(`/${role}/edit_profile`)
    const d = data.user_details
    form.value = { full_name: d.full_name, address: d.address, pincode: d.pincode, password: '' }
    email.value = d.email_id || ''
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const save = async () => {
  error.value = ''
  saved.value = false
  busy.value = true
  try {
    await api.put(`/${role}/edit_profile`, form.value)
    form.value.password = ''
    saved.value = true
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell eyebrow="Account" title="Profile" :lead="email">
    <form class="panel profile" @submit.prevent="save">
      <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
      <p v-if="saved" class="notice notice-ok" role="status">Profile saved.</p>
      <label class="field">
        <span class="field-label">Full name</span>
        <input v-model.trim="form.full_name" class="input" autocomplete="name" required />
      </label>
      <label class="field">
        <span class="field-label">Address</span>
        <input v-model.trim="form.address" class="input" autocomplete="street-address" required />
      </label>
      <label class="field">
        <span class="field-label">Pincode</span>
        <input v-model.number="form.pincode" class="input num" type="number" autocomplete="postal-code" required />
      </label>
      <label class="field">
        <span class="field-label">New password</span>
        <input v-model="form.password" class="input" type="password" autocomplete="new-password" />
        <span class="field-hint">Leave empty to keep your current password.</span>
      </label>
      <button type="submit" class="btn btn-primary submit" :disabled="busy">{{ busy ? 'Saving…' : 'Save profile' }}</button>
    </form>
  </AppShell>
</template>

<style scoped>
.profile { max-width: 520px; }
.profile .notice { margin: 0 0 14px; }
.submit { margin-top: 20px; }
</style>
