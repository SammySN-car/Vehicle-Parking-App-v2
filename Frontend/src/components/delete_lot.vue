<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import AppShell from './AppShell.vue'

// This page used to delete the lot as soon as it opened. Now it asks first.
const route = useRoute()
const router = useRouter()
const lotId = Number(route.params.lot_id)
const lot = ref(null)
const error = ref('')
const busy = ref(false)

onMounted(async () => {
  try {
    const { data } = await api.get(`/admin/edit_lot/${lotId}`)
    lot.value = data.lot_details
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const remove = async () => {
  error.value = ''
  busy.value = true
  try {
    await api.delete(`/admin/delete_lot/${lotId}`)
    router.push('/admin/home')
  } catch (err) {
    error.value = err.response?.status === 409
      ? 'Some spots in this lot are taken. Delete it after every car has left.'
      : errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell :eyebrow="`Lot ${lotId}`" title="Delete lot">
    <div class="panel confirm">
      <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
      <template v-if="lot">
        <p>
          Delete <strong>{{ lot.prime_location_name }}</strong> and its
          <span class="num">{{ lot.maximum_number_of_spots }}</span> spots? Its booking history is deleted too.
          This cannot be undone.
        </p>
        <div class="actions">
          <button type="button" class="btn btn-danger" :disabled="busy" @click="remove">
            {{ busy ? 'Deleting…' : 'Delete lot' }}
          </button>
          <router-link to="/admin/home" class="btn btn-secondary">Keep it</router-link>
        </div>
      </template>
    </div>
  </AppShell>
</template>

<style scoped>
.confirm { max-width: 560px; }
.confirm p { margin-top: 0; }
.confirm .notice { margin-bottom: 14px; }
</style>
