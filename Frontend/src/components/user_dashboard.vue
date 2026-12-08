<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import { formatTime, rupees } from '@/session'
import AppShell from './AppShell.vue'

const booked = ref([])
const released = ref([])
const lots = ref([])
const results = ref(null)
const term = ref('')
const error = ref('')
const loading = ref(true)
const searching = ref(false)

// CSV export: started here, then polled until the worker has written the file.
const exportState = ref('idle') // idle | working | ready | failed
const exportUrl = ref('')
let poll = null

async function load() {
  try {
    const { data } = await api.get('/user/home')
    booked.value = data.booked
    released.value = data.released
    lots.value = data.details
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    loading.value = false
  }
}

async function search() {
  if (!term.value.trim()) {
    results.value = null
    return
  }
  searching.value = true
  try {
    const { data } = await api.post('/user/home', { search_term: term.value.trim() })
    results.value = data.lots
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    searching.value = false
  }
}

async function checkExport() {
  const fileName = localStorage.getItem('file_name')
  if (!fileName || fileName === 'none') return
  try {
    const res = await api.get(`/user/export_csv/${fileName}`, { responseType: 'blob' })
    exportUrl.value = URL.createObjectURL(res.data)
    exportState.value = 'ready'
    stopPolling()
  } catch {
    /* not written yet; keep waiting */
  }
}
function stopPolling() {
  if (poll) clearInterval(poll)
  poll = null
}
async function startExport() {
  exportState.value = 'working'
  try {
    const { data } = await api.get('/user/export_csv')
    localStorage.setItem('file_name', data.file_name)
    stopPolling()
    poll = setInterval(checkExport, 3000)
  } catch {
    exportState.value = 'failed'
  }
}
function forgetExport() {
  localStorage.removeItem('file_name')
  if (exportUrl.value) URL.revokeObjectURL(exportUrl.value)
  exportState.value = 'idle'
}

onMounted(() => {
  load()
  const pending = localStorage.getItem('file_name')
  if (pending && pending !== 'none') {
    exportState.value = 'working'
    checkExport()
    poll = setInterval(checkExport, 3000)
  }
})
onBeforeUnmount(stopPolling)

const shownLots = computed(() => results.value ?? lots.value)
</script>

<template>
  <AppShell eyebrow="Driver" title="Park" lead="Pick a lot with free bays. You pay by the hour when you leave.">
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>

    <section v-if="booked.length" class="parked" aria-labelledby="parked-title">
      <h2 id="parked-title" class="section-title">Parked now</h2>
      <div class="tickets">
        <article v-for="b in booked" :key="b.id" class="ticket">
          <div class="ticket-main">
            <span class="plate">{{ b.vehicle_number }}</span>
            <h3>{{ b.prime_location_name }}</h3>
            <p class="muted num">Since {{ formatTime(b.parking_timestamp) }}</p>
            <p class="muted num">{{ rupees(b.price) }} per hour</p>
          </div>
          <router-link :to="`/user/release/${b.id}`" class="btn btn-primary">Release</router-link>
        </article>
      </div>
    </section>

    <section class="panel" aria-labelledby="lots-title">
      <div class="lots-head">
        <h2 id="lots-title" class="section-title">{{ results ? 'Search results' : 'Lots with free bays' }}</h2>
        <form class="search" role="search" @submit.prevent="search">
          <label class="sr-only" for="lot-search">Search lots</label>
          <input id="lot-search" v-model="term" class="input" type="search" placeholder="Area name or pincode" @search="search" />
          <button class="btn btn-secondary" type="submit" :disabled="searching">Search</button>
        </form>
      </div>

      <p v-if="loading" class="muted">Loading lots…</p>
      <div v-else-if="!shownLots.length" class="empty">
        <strong>{{ results ? 'No free lots match that search' : 'Every lot is full right now' }}</strong>
        <span v-if="results">Try a nearby pincode, or <button class="linkish" type="button" @click="term = ''; results = null">show all lots</button>.</span>
      </div>
      <ul v-else class="lot-list">
        <li v-for="lot in shownLots" :key="lot.id" class="lot-row">
          <div>
            <strong>{{ lot.prime_location_name }}</strong>
            <span class="muted addr">{{ lot.address }}<template v-if="lot.pincode"> · <span class="num">{{ lot.pincode }}</span></template></span>
          </div>
          <span class="num price">{{ rupees(lot.price) }}/h</span>
          <span class="status status-free">{{ lot.available }} free</span>
          <router-link :to="`/user/book/${lot.id}`" class="btn btn-primary btn-sm">Book</router-link>
        </li>
      </ul>
    </section>

    <section class="panel" aria-labelledby="history-title">
      <div class="lots-head">
        <h2 id="history-title" class="section-title">History</h2>
        <div class="export">
          <button v-if="exportState === 'idle' || exportState === 'failed'" class="btn btn-secondary btn-sm" type="button" @click="startExport">
            Export as CSV
          </button>
          <span v-else-if="exportState === 'working'" class="muted">Preparing your CSV…</span>
          <template v-else>
            <a :href="exportUrl" download="parking-history.csv" class="btn btn-primary btn-sm">Download CSV</a>
            <button class="btn btn-secondary btn-sm" type="button" @click="forgetExport">Done</button>
          </template>
          <span v-if="exportState === 'failed'" class="notice notice-error small">Export could not start. Is the worker running?</span>
        </div>
      </div>
      <div v-if="!released.length" class="empty"><strong>No finished bookings yet</strong></div>
      <div v-else class="table-wrap">
        <table class="table">
          <thead><tr><th>Lot</th><th>Vehicle</th><th>Parked</th><th>Left</th><th>Paid</th></tr></thead>
          <tbody>
            <tr v-for="r in released" :key="r.id">
              <td>{{ r.prime_location_name }}</td>
              <td><span class="plate">{{ r.vehicle_number }}</span></td>
              <td class="num">{{ formatTime(r.parking_timestamp) }}</td>
              <td class="num">{{ formatTime(r.leaving_timestamp) }}</td>
              <td class="num">{{ rupees(r.parking_cost) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </section>
  </AppShell>
</template>

<style scoped>
.parked { margin-bottom: 16px; }
.tickets { display: grid; gap: 12px; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); }
.ticket {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius);
  border-left: 6px solid var(--paint); padding: 16px;
}
.ticket h3 { margin: 8px 0 2px; font-size: 17px; }
.ticket p { margin: 0; font-size: 13px; }
.panel + .panel, .parked + .panel { margin-top: 16px; }
.lots-head { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 12px; }
.lots-head .section-title { margin: 0; }
.search { display: flex; gap: 8px; flex: 0 1 380px; }
.lot-list { list-style: none; margin: 0; padding: 0; }
.lot-row {
  display: grid; grid-template-columns: 1fr auto auto auto; align-items: center; gap: 16px;
  padding: 12px 0; border-top: 1px solid var(--line);
}
.lot-row:first-child { border-top: 0; }
.addr { display: block; font-size: 13px; }
.price { font-weight: 600; }
.export { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.small { padding: 4px 10px; font-size: 13px; }
.linkish { background: none; border: 0; padding: 0; color: var(--sign); text-decoration: underline; cursor: pointer; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); }
@media (max-width: 600px) {
  .lot-row { grid-template-columns: 1fr auto; row-gap: 6px; }
  .lot-row > div { grid-column: 1 / -1; }
  .lot-row .price { grid-column: 1; }
  .lot-row .status { grid-column: 2; justify-self: end; }
  .lot-row .btn { grid-column: 1 / -1; }
}
</style>
