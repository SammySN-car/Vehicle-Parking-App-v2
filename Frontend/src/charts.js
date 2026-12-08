import { BarController, BarElement, CategoryScale, Chart, Legend, LinearScale, Tooltip } from 'chart.js'

Chart.register(BarController, BarElement, CategoryScale, LinearScale, Legend, Tooltip)

const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim()

// Bar charts in the app's own colours and type.
export function barChart(canvas, { labels, datasets, horizontal = false, stacked = false, money = false }) {
  const ink = css('--muted')
  const grid = css('--line')
  const font = { family: css('--body') || 'sans-serif', size: 12 }
  const format = (v) => (money ? `₹${Number(v).toLocaleString('en-IN')}` : v)
  const valueAxis = { beginAtZero: true, stacked, ticks: { precision: 0, color: ink, font, callback: format }, grid: { color: grid } }
  const labelAxis = { stacked, ticks: { color: ink, font }, grid: { display: false } }
  return new Chart(canvas, {
    type: 'bar',
    data: { labels, datasets: datasets.map((d) => ({ borderRadius: 4, maxBarThickness: 36, ...d })) },
    options: {
      indexAxis: horizontal ? 'y' : 'x',
      responsive: true,
      maintainAspectRatio: false,
      animation: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? false : { duration: 300 },
      plugins: {
        legend: { display: datasets.length > 1, labels: { color: ink, font, boxWidth: 12 } },
        tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${format(c.parsed[horizontal ? 'x' : 'y'])}` } },
      },
      scales: horizontal ? { x: valueAxis, y: labelAxis } : { x: labelAxis, y: valueAxis },
    },
  })
}

export { css }
