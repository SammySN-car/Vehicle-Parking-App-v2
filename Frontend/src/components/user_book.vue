<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import { rupees } from '@/session'
import AppShell from './AppShell.vue'

const route = useRoute()
const router = useRouter()
const lotId = Number(route.params.lot_id)
const lot = ref(null)
const vehicle = ref('')
const error = ref('')
const busy = ref(false)

onMounted(async () => {
  try {
    const { data } = await api.get(`/user/book/${lotId}`)
    lot.value = data.lot
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const book = async () => {
  error.value = ''
  busy.value = true
  try {
    // The server assigns the first free spot in this lot.
    await api.post(`/user/book/${lotId}`, { vehicle_number: vehicle.value })
    router.push('/user/home')
  } catch (err) {
    error.value = errorMessage(err)
    busy.value = false
  }
}
</script>

<template>
  <AppShell eyebrow="Book a spot" :title="lot ? lot.prime_location_name : 'Book a spot'"
    :lead="lot ? `${lot.address} · ${lot.pincode}` : ''">
    <template #actions><router-link to="/user/home" class="btn btn-secondary">Back</router-link></template>
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>

    <form v-if="lot" class="panel book" @submit.prevent="book">
      <dl class="facts">
        <div><dt>Rate</dt><dd class="num">{{ rupees(lot.price) }} per hour</dd></div>
        <div><dt>Free bays</dt><dd class="num">{{ lot.available }} of {{ lot.maximum_number_of_spots }}</dd></div>
      </dl>
      <label class="field">
        <span class="field-label">Vehicle number</span>
        <input v-model.trim="vehicle" class="input plate-input" required maxlength="16" autocomplete="off"
          placeholder="MH 01 AB 1234" />
        <span class="field-hint">You'll be given the first free bay. Billing starts now and rounds to whole hours, minimum one.</span>
      </label>
      <button type="submit" class="btn btn-primary submit" :disabled="busy || !vehicle">{{ busy ? 'Booking…' : 'Book a spot' }}</button>
    </form>
  </AppShell>
</template>

<style scoped>
.book { max-width: 520px; }
.facts { display: flex; flex-wrap: wrap; gap: 28px; margin: 0 0 20px; }
.facts dt { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.facts dd { margin: 2px 0 0; font-weight: 600; font-size: 17px; }
.plate-input { font-family: var(--mono); font-weight: 600; letter-spacing: .08em; text-transform: uppercase; border: 2px solid var(--ink); }
.submit { margin-top: 18px; }
</style>
