<script setup>
// Shared by "Add a lot" and "Edit lot".
const form = defineModel({ type: Object, required: true })
defineProps({ submitLabel: { type: String, required: true }, busy: Boolean, note: { type: String, default: '' } })
defineEmits(['submit'])
</script>

<template>
  <form class="panel lot-form" @submit.prevent="$emit('submit')">
    <label class="field">
      <span class="field-label">Location name</span>
      <input v-model.trim="form.prime_location_name" class="input" required placeholder="e.g. Andheri Station East" />
    </label>
    <label class="field">
      <span class="field-label">Address</span>
      <input v-model.trim="form.address" class="input" required />
    </label>
    <div class="form-row field">
      <label class="field">
        <span class="field-label">Pincode</span>
        <input v-model.number="form.pincode" class="input num" type="number" min="100000" max="999999" required />
      </label>
      <label class="field">
        <span class="field-label">Price per hour (₹)</span>
        <input v-model.number="form.price" class="input num" type="number" min="1" required />
      </label>
      <label class="field">
        <span class="field-label">Number of spots</span>
        <input v-model.number="form.maximum_number_of_spots" class="input num" type="number" min="1" max="500" required />
      </label>
    </div>
    <p v-if="note" class="field-hint">{{ note }}</p>
    <div class="actions submit-row">
      <button type="submit" class="btn btn-primary" :disabled="busy">{{ busy ? 'Saving…' : submitLabel }}</button>
      <router-link to="/admin/home" class="btn btn-secondary">Cancel</router-link>
    </div>
  </form>
</template>

<style scoped>
.lot-form { max-width: 640px; }
.submit-row { margin-top: 20px; }
</style>
