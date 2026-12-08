<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import { barChart, css } from '@/charts'
import { rupees } from '@/session'
import AppShell from './AppShell.vue'

const canvas = ref(null)
const rows = ref(null)
const error = ref('')
let chart = null

onMounted(async () => {
  try {
    const { data } = await api.get('/user/summary')
    rows.value = data.summary || []
    if (!rows.value.length) return
    await nextTick()
    chart = barChart(canvas.value, {
      labels: rows.value.map((r) => r.name || `Lot ${r.lot_id}`),
      datasets: [{ label: 'Visits', data: rows.value.map((r) => r.used), backgroundColor: css('--sign') }],
    })
  } catch (err) {
    error.value = errorMessage(err)
  }
})
onBeforeUnmount(() => chart?.destroy())

const visits = computed(() => (rows.value || []).reduce((n, r) => n + r.used, 0))
const spent = computed(() => (rows.value || []).reduce((n, r) => n + (r.spent || 0), 0))
</script>

<template>
  <AppShell eyebrow="Driver" title="My summary" lead="Where you've parked, counting finished bookings.">
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <template v-if="rows">
      <div v-if="!rows.length" class="panel empty">
        <strong>No finished bookings yet</strong>Release a spot after parking and it shows up here.
        <div style="margin-top: 14px"><router-link to="/user/home" class="btn btn-primary">Find a spot</router-link></div>
      </div>
      <template v-else>
        <dl class="tally">
          <div><dt>Visits</dt><dd class="num">{{ visits }}</dd></div>
          <div><dt>Lots used</dt><dd class="num">{{ rows.length }}</dd></div>
          <div><dt>Spent</dt><dd class="num">{{ rupees(spent) }}</dd></div>
        </dl>
        <section class="panel">
          <h2 class="section-title">Visits by lot</h2>
          <div class="chart"><canvas ref="canvas" role="img" aria-label="Visits per lot" /></div>
        </section>
      </template>
    </template>
  </AppShell>
</template>

<style scoped>
.tally { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin: 0 0 16px; }
.tally div { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 12px 16px; }
.tally dt { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.tally dd { margin: 2px 0 0; font-size: 26px; font-weight: 600; }
.chart { position: relative; height: 300px; }
</style>
