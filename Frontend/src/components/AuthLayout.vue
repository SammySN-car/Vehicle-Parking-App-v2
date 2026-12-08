<script setup>
import BayMap from './BayMap.vue'

defineProps({ title: { type: String, required: true }, lead: { type: String, default: '' } })

// A decorative lot for the sign-in screen.
const demo = Array.from({ length: 12 }, (_, i) => ({ id: i + 1, status: [1, 2, 5, 9, 10].includes(i) ? 'O' : 'A' }))
</script>

<template>
  <div class="auth">
    <aside class="art" aria-hidden="true">
      <div class="brand"><span class="sign">P</span>Vehicle Parking</div>
      <div class="art-copy">
        <p class="big">Find a bay.<br />Park.<br />Pay by the hour.</p>
        <BayMap :spots="demo" compact />
        <p class="legend"><span class="dot free" />free <span class="dot taken" />taken</p>
      </div>
    </aside>
    <main class="form-side">
      <div class="form-card">
        <h1 class="page-title">{{ title }}</h1>
        <p v-if="lead" class="page-lead">{{ lead }}</p>
        <slot />
      </div>
    </main>
  </div>
</template>

<style scoped>
.auth { min-height: 100vh; display: grid; grid-template-columns: minmax(320px, 5fr) 6fr; }
.art {
  background: var(--tarmac); color: #fff; padding: 32px clamp(24px, 4vw, 56px);
  display: flex; flex-direction: column; justify-content: space-between;
  box-shadow: inset -4px 0 0 var(--paint);
}
.brand { display: flex; align-items: center; gap: 10px; font-family: var(--display); font-weight: 600; font-size: 20px; text-transform: uppercase; letter-spacing: .03em; }
.sign { width: 34px; height: 34px; border-radius: 6px; background: var(--sign); border: 2px solid #fff; display: grid; place-items: center; font-weight: 700; font-size: 24px; }
.big { font-family: var(--display); font-weight: 700; font-size: clamp(36px, 4.4vw, 56px); line-height: .98; text-transform: uppercase; margin: 0 0 28px; }
.legend { display: flex; align-items: center; gap: 8px; font-family: var(--mono); font-size: 12px; color: #aeb7c0; margin: 12px 0 0; }
.dot { width: 9px; height: 9px; border-radius: 50%; display: inline-block; }
.dot.free { background: #6fd0a2; } .dot.taken { background: var(--taken); margin-left: 10px; }
.form-side { display: grid; place-items: center; padding: 40px 16px; }
.form-card { width: 100%; max-width: 420px; }
.form-card :deep(form) { margin-top: 24px; }
@media (max-width: 820px) {
  .auth { grid-template-columns: 1fr; }
  .art { box-shadow: inset 0 -4px 0 var(--paint); padding: 20px 16px; }
  .art-copy { display: none; }
  .form-side { place-items: start center; padding-top: 28px; }
}
</style>
