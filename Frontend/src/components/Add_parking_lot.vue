<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api, { errorMessage } from '@/api'
import AppShell from './AppShell.vue'
import LotForm from './LotForm.vue'

const form = ref({ prime_location_name: '', address: '', pincode: '', price: '', maximum_number_of_spots: '' })
const error = ref('')
const busy = ref(false)
const router = useRouter()

const addLot = async () => {
  error.value = ''
  busy.value = true
  try {
    await api.post('/admin/add_lot', form.value)
    router.push('/admin/home')
  } catch (err) {
    error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell eyebrow="Lots" title="Add a lot" lead="Its spots are created for you, all free.">
    <p v-if="error" class="notice notice-error" role="alert" style="margin-bottom: 16px">{{ error }}</p>
    <LotForm v-model="form" submit-label="Add lot" :busy="busy" @submit="addLot" />
  </AppShell>
</template>
