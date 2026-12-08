<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import { formatTime, rupees } from '@/session'
import AppShell from './AppShell.vue'

const route = useRoute()
const router = useRouter()
const reservationId = Number(route.params.reservation_id)
const info = ref(null)
const error = ref('')
const busy = ref(false)
const paid = ref(null)

onMounted(async () => {
  try {
    const { data } = await api.get(`/user/release/${reservationId}`)
    info.value = data
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const release = async () => {
  error.value = ''
  busy.value = true
  try {
    const { data } = await api.post(`/user/release/${reservationId}`, {})
    paid.value = data.parking_cost
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell eyebrow="Release" title="Leave and pay">
    <template #actions><router-link to="/user/home" class="btn btn-secondary">Back</router-link></template>
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>

    <div v-if="info" class="panel receipt">
      <div class="receipt-head">
        <span class="plate">{{ info.reservation.vehicle_number }}</span>
        <span class="muted">{{ info.reservation.prime_location_name }} · spot <span class="num">{{ info.reservation.spot_id }}</span></span>
      </div>
      <dl class="lines">
        <div><dt>Parked</dt><dd class="num">{{ formatTime(info.reservation.parking_timestamp) }}</dd></div>
        <div><dt>Leaving</dt><dd class="num">{{ formatTime(info.leaving_timestamp) }}</dd></div>
        <div v-if="info.hours"><dt>Billed hours</dt><dd class="num">{{ info.hours }} × {{ rupees(info.reservation.price) }}</dd></div>
        <div class="total"><dt>{{ paid !== null || info.reservation.leaving_timestamp ? 'Paid' : 'To pay' }}</dt><dd class="num">{{ rupees(paid ?? info.parking_cost) }}</dd></div>
      </dl>

      <template v-if="paid !== null">
        <p class="notice notice-ok" role="status">Released. The bay is free for the next car.</p>
        <router-link to="/user/home" class="btn btn-primary">Done</router-link>
      </template>
      <p v-else-if="info.reservation.leaving_timestamp" class="notice">This booking was already released.</p>
      <button v-else type="button" class="btn btn-primary btn-block" :disabled="busy" @click="release">
        {{ busy ? 'Releasing…' : `Release and pay ${rupees(info.parking_cost)}` }}
      </button>
    </div>
  </AppShell>
</template>

<style scoped>
.receipt { max-width: 480px; }
.receipt-head { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; margin-bottom: 16px; }
.lines { margin: 0 0 20px; border-top: 1px dashed var(--line-strong); }
.lines div { display: flex; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px dashed var(--line-strong); }
.lines dt { color: var(--muted); }
.lines dd { margin: 0; font-weight: 600; }
.lines .total dt { color: var(--ink); font-weight: 600; }
.lines .total dd { font-size: 22px; }
.notice { margin-bottom: 14px; }
</style>
