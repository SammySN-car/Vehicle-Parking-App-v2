<script setup>
import { computed, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import { rupees } from '@/session'
import AppShell from './AppShell.vue'
import BayMap from './BayMap.vue'

const lots = ref([])
const error = ref('')
const loading = ref(true)

onMounted(async () => {
  try {
    const { data } = await api.get('/admin/home')
    lots.value = data.all_lot
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
})

const totals = computed(() => {
  const spots = lots.value.reduce((n, lot) => n + lot.spots.length, 0)
  const taken = lots.value.reduce((n, lot) => n + lot.Occupied, 0)
  return { lots: lots.value.length, spots, taken, free: spots - taken }
})
</script>

<template>
  <AppShell eyebrow="Admin" title="Parking lots" lead="Every lot and its bays. Select a bay to see who is parked there.">
    <template #actions>
      <router-link to="/admin/add_lot" class="btn btn-primary">Add a lot</router-link>
    </template>

    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>

    <dl v-if="lots.length" class="tally" aria-label="Totals">
      <div><dt>Lots</dt><dd class="num">{{ totals.lots }}</dd></div>
      <div><dt>Spots</dt><dd class="num">{{ totals.spots }}</dd></div>
      <div><dt>Free now</dt><dd class="num free">{{ totals.free }}</dd></div>
      <div><dt>Taken now</dt><dd class="num taken">{{ totals.taken }}</dd></div>
    </dl>

    <p v-if="loading" class="muted">Loading lots…</p>
    <div v-else-if="!lots.length && !error" class="panel empty">
      <strong>No parking lots yet</strong>
      Add your first lot to create its spots.
      <div style="margin-top: 14px"><router-link to="/admin/add_lot" class="btn btn-primary">Add a lot</router-link></div>
    </div>

    <article v-for="lot in lots" :key="lot.id" class="panel lot">
      <header class="lot-head">
        <div>
          <p class="eyebrow">Lot {{ lot.id }} · {{ lot.pincode }}</p>
          <h2 class="section-title">{{ lot.prime_location_name }}</h2>
          <p class="muted addr">{{ lot.address }}</p>
        </div>
        <div class="lot-meta">
          <span class="price num">{{ rupees(lot.price) }}<small>/hour</small></span>
          <span class="status status-free">{{ lot.Available }} free</span>
          <span class="status status-taken">{{ lot.Occupied }} taken</span>
        </div>
      </header>
      <BayMap :spots="lot.spots" :link-to="(spot) => `/admin/spot/${spot.id}`" />
      <div class="actions lot-actions">
        <router-link :to="`/admin/edit_lot/${lot.id}`" class="btn btn-secondary btn-sm">Edit lot</router-link>
        <router-link :to="`/admin/delete_lot/${lot.id}`" class="btn btn-danger btn-sm">Delete lot</router-link>
      </div>
    </article>
  </AppShell>
</template>

<style scoped>
.tally { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 12px; margin: 0 0 20px; }
.tally div { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 12px 16px; }
.tally dt { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.tally dd { margin: 2px 0 0; font-size: 26px; font-weight: 600; }
.tally .free { color: var(--free); } .tally .taken { color: var(--taken); }
.lot + .lot { margin-top: 16px; }
.lot-head { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.lot-head .section-title { margin: 0; }
.addr { margin: 2px 0 0; font-size: 14px; }
.lot-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 14px; }
.price { font-size: 18px; font-weight: 600; }
.price small { font-size: 12px; color: var(--muted); font-weight: 500; margin-left: 2px; }
.lot-actions { margin-top: 14px; }
</style>
