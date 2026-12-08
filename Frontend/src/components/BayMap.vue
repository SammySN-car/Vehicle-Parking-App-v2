<script setup>
// A lot drawn from above: one painted bay per spot. Taken bays hold a car.
defineProps({
  spots: { type: Array, required: true },
  linkTo: { type: Function, default: null },
  compact: { type: Boolean, default: false },
})
</script>

<template>
  <div class="lot" :class="{ compact }" role="list" aria-label="Parking spots">
    <component
      :is="linkTo ? 'router-link' : 'div'"
      v-for="(spot, index) in spots"
      :key="spot.id"
      :to="linkTo ? linkTo(spot) : undefined"
      class="bay"
      :class="spot.status === 'O' ? 'taken' : 'free'"
      role="listitem"
      :aria-label="`Spot ${index + 1} (id ${spot.id}), ${spot.status === 'O' ? 'taken' : 'free'}`"
      :title="`Spot ${spot.id} · ${spot.status === 'O' ? 'taken' : 'free'}`"
    >
      <span class="car" v-if="spot.status === 'O'" aria-hidden="true" />
      <span class="bay-no">{{ String(index + 1).padStart(2, '0') }}</span>
    </component>
    <p v-if="!spots.length" class="none">No spots in this lot.</p>
  </div>
</template>

<style scoped>
.lot {
  --bay: 46px;
  background: var(--tarmac);
  border-radius: 8px;
  padding: 10px 10px 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(var(--bay), 1fr));
  row-gap: 14px;
  padding-bottom: 10px;
  /* painted lines: each bay's left edge, plus the lane edge along the bottom */
  border-bottom: 3px solid var(--paint);
}
.lot.compact { --bay: 34px; }
.bay {
  position: relative;
  height: calc(var(--bay) * 1.5);
  /* each bay paints half of the shared line on both sides, so wrapped rows close cleanly */
  border-left: 1px solid var(--paint);
  border-right: 1px solid var(--paint);
  display: flex; align-items: flex-end; justify-content: center;
  padding-bottom: 6px; text-decoration: none;
}
.bay-no { font-family: var(--mono); font-size: 11px; font-weight: 600; color: #9fd9bd; }
.taken .bay-no { color: #f0b4b1; }
.compact .bay-no { font-size: 10px; }
.compact .car { height: 44%; top: 6px; }
.car {
  position: absolute; top: 8px; left: 50%; transform: translateX(-50%);
  width: 58%; height: 52%; border-radius: 7px 7px 5px 5px;
  background: var(--taken);
  box-shadow: inset 0 6px 0 rgba(255, 255, 255, .22), inset 0 -5px 0 rgba(0, 0, 0, .18);
}
a.bay:hover { background: var(--tarmac-2); }
a.bay:focus-visible { outline-offset: -3px; }
.none { color: #c9d0d7; margin: 0; padding: 12px 4px 14px; font-size: 14px; grid-column: 1 / -1; }
</style>
