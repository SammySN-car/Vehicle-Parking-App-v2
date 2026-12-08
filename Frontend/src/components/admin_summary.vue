<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import api, { errorMessage } from '@/api'
import { barChart, css } from '@/charts'
import { rupees } from '@/session'
import AppShell from './AppShell.vue'

const spotsCanvas = ref(null)
const revenueCanvas = ref(null)
const summary = ref(null)
const error = ref('')
const charts = []

onMounted(async () => {
  try {
    const { data } = await api.get('/admin/summary')
    summary.value = data.summary
    if (!data.summary.loty.length) return
    await nextTick()
    const labels = data.summary.loty.map((id, i) => data.summary.names?.[i] || `Lot ${id}`)
    charts.push(barChart(spotsCanvas.value, {
      labels,
      stacked: true,
      datasets: [
        { label: 'Free', data: data.summary.availablety, backgroundColor: css('--free') },
        { label: 'Taken', data: data.summary.occupiedity, backgroundColor: css('--taken') },
      ],
    }))
    charts.push(barChart(revenueCanvas.value, {
      labels,
      horizontal: true,
      money: true,
      datasets: [{ label: 'Revenue', data: data.summary.revenuety, backgroundColor: css('--sign') }],
    }))
  } catch (err) {
    error.value = errorMessage(err)
  }
})
onBeforeUnmount(() => charts.forEach((c) => c.destroy()))

const total = (key) => (summary.value?.[key] ?? 0)
</script>

<template>
  <AppShell eyebrow="Admin" title="Summary" lead="Occupancy right now, and revenue from released bookings.">
    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>

    <template v-if="summary">
      <div v-if="!summary.loty.length" class="panel empty">
        <strong>Nothing to summarise yet</strong>Add a lot and the charts appear here.
      </div>
      <template v-else>
        <dl class="tally">
          <div><dt>Free now</dt><dd class="num" style="color: var(--free)">{{ total('total_available') }}</dd></div>
          <div><dt>Taken now</dt><dd class="num" style="color: var(--taken)">{{ total('total_occupied') }}</dd></div>
          <div><dt>Revenue to date</dt><dd class="num">{{ rupees(total('total_revenue')) }}</dd></div>
        </dl>
        <div class="grid-2">
          <section class="panel">
            <h2 class="section-title">Spots by lot</h2>
            <div class="chart"><canvas ref="spotsCanvas" aria-label="Free and taken spots per lot" role="img" /></div>
          </section>
          <section class="panel">
            <h2 class="section-title">Revenue by lot</h2>
            <div class="chart"><canvas ref="revenueCanvas" aria-label="Revenue per lot" role="img" /></div>
          </section>
        </div>
      </template>
    </template>
  </AppShell>
</template>

<style scoped>
.tally { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 12px; margin: 0 0 16px; }
.tally div { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 12px 16px; }
.tally dt { font-size: 12px; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.tally dd { margin: 2px 0 0; font-size: 26px; font-weight: 600; }
.chart { position: relative; height: 300px; }
</style>
