<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import { formatTime, rupees } from '@/session'
import AppShell from './AppShell.vue'

const route = useRoute()
const router = useRouter()
const spotId = Number(route.params.spot_id)
const spot = ref(null)
const error = ref('')
const confirming = ref(false)
const busy = ref(false)

onMounted(async () => {
  try {
    const { data } = await api.get(`/admin/spot/${spotId}`)
    spot.value = data.spots
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const remove = async () => {
  busy.value = true
  try {
    await api.delete(`/admin/spot/${spotId}`)
    router.push('/admin/home')
  } catch (err) {
    error.value = errorMessage(err)
    busy.value = false
  }
}
</script>

<template>
  <AppShell :eyebrow="spot ? `${spot.prime_location_name} · lot ${spot.lot_id}` : 'Spot'" :title="`Spot ${spotId}`">
    <template #actions><router-link to="/admin/home" class="btn btn-secondary">Back to lots</router-link></template>
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>

    <div v-if="spot" class="panel spot">
      <p class="status" :class="spot.status === 'O' ? 'status-taken' : 'status-free'">
        {{ spot.status === 'O' ? 'Taken' : 'Free' }}
      </p>

      <dl v-if="spot.occupied" class="facts">
        <div><dt>Vehicle</dt><dd><span class="plate">{{ spot.occupied.vehicle_number }}</span></dd></div>
        <div><dt>Driver ID</dt><dd class="num">{{ spot.occupied.user_id }}</dd></div>
        <div><dt>Parked since</dt><dd class="num">{{ formatTime(spot.occupied.parking_timestamp) }}</dd></div>
        <div><dt>Bill so far</dt><dd class="num">{{ spot.occupied.parking_cost ? rupees(spot.occupied.parking_cost) : 'Calculated on release' }}</dd></div>
      </dl>

      <template v-else>
        <p class="muted">No car here. You can remove this spot; the lot's capacity drops by one.</p>
        <div v-if="!confirming" class="actions">
          <button type="button" class="btn btn-danger" @click="confirming = true">Remove spot</button>
        </div>
        <div v-else class="actions">
          <button type="button" class="btn btn-danger" :disabled="busy" @click="remove">{{ busy ? 'Removing…' : 'Yes, remove it' }}</button>
          <button type="button" class="btn btn-secondary" @click="confirming = false">Cancel</button>
        </div>
      </template>
    </div>
  </AppShell>
</template>

<style scoped>
.spot { max-width: 560px; }
.spot > .status { margin-top: 0; font-size: 15px; }
.facts { display: grid; gap: 14px; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); margin: 0; }
.facts dt { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.facts dd { margin: 4px 0 0; font-weight: 600; }
</style>
