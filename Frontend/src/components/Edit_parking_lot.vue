<script setup>
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import AppShell from './AppShell.vue'
import LotForm from './LotForm.vue'

const form = ref({ prime_location_name: '', address: '', pincode: '', price: '', maximum_number_of_spots: '' })
const error = ref('')
const busy = ref(false)
const loaded = ref(false)
const route = useRoute()
const router = useRouter()
const lotId = Number(route.params.lot_id)

onMounted(async () => {
  try {
    const { data } = await api.get(`/admin/edit_lot/${lotId}`)
    form.value = { ...data.lot_details }
    loaded.value = true
  } catch (err) {
    error.value = errorMessage(err)
  }
})

const save = async () => {
  error.value = ''
  busy.value = true
  try {
    await api.put(`/admin/edit_lot/${lotId}`, form.value)
    router.push('/admin/home')
  } catch (err) {
    error.value = err.response?.status === 409
      ? 'Some of the spots you are removing are taken. Wait until they are released, or keep more spots.'
      : errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell :eyebrow="`Lot ${lotId}`" title="Edit lot" lead="Changing the price affects bookings released from now on.">
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>
    <LotForm v-if="loaded" v-model="form" submit-label="Save changes" :busy="busy"
      note="Fewer spots removes free bays only; taken bays are never removed." @submit="save" />
  </AppShell>
</template>
