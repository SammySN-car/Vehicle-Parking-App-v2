<script setup>
import { ref } from 'vue'
import api, { errorMessage } from '@/api'
import { rupees } from '@/session'
import AppShell from './AppShell.vue'
import UserTable from './UserTable.vue'

const form = ref({ search_by: 'prime_location_name', search_term: '' })
const results = ref([])
const searchedBy = ref('')
const error = ref('')
const notFound = ref(false)
const busy = ref(false)

const search = async () => {
  error.value = ''
  notFound.value = false
  busy.value = true
  try {
    const { data } = await api.post('/admin/search', form.value)
    results.value = data.results
    searchedBy.value = form.value.search_by
  } catch (err) {
    results.value = []
    // The API answers 404 when nothing matches; that is an empty result, not an error.
    if (err.response?.status === 404) notFound.value = true
    else error.value = errorMessage(err)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppShell eyebrow="Admin" title="Search" lead="Find a lot by name, or a driver by their ID.">
    <form class="panel search" @submit.prevent="search">
      <div class="search-row">
        <label class="field">
          <span class="field-label">Search for</span>
          <select v-model="form.search_by" class="select">
            <option value="prime_location_name">Lot name</option>
            <option value="user_id">Driver ID</option>
          </select>
        </label>
        <label class="field grow">
          <span class="field-label">{{ form.search_by === 'user_id' ? 'Driver ID' : 'Name contains' }}</span>
          <input v-model.trim="form.search_term" class="input" :inputmode="form.search_by === 'user_id' ? 'numeric' : 'text'" required />
        </label>
        <button type="submit" class="btn btn-primary" :disabled="busy">{{ busy ? 'Searching…' : 'Search' }}</button>
      </div>
    </form>

    <p v-if="error" class="notice notice-error" role="alert">{{ error }}</p>
    <div v-if="notFound" class="panel empty"><strong>Nothing found</strong>Check the spelling, or try part of the name.</div>

    <div v-if="results.length" class="panel">
      <UserTable v-if="searchedBy === 'user_id'" :users="results" />
      <div v-else class="table-wrap">
        <table class="table">
          <thead>
            <tr><th>Lot</th><th>Address</th><th>Price</th><th>Free</th><th>Taken</th><th /></tr>
          </thead>
          <tbody>
            <tr v-for="lot in results" :key="lot.id">
              <td><strong>{{ lot.prime_location_name }}</strong><br /><span class="muted num">Lot {{ lot.id }}</span></td>
              <td class="muted">{{ lot.address }}, <span class="num">{{ lot.pincode }}</span></td>
              <td class="num">{{ rupees(lot.price) }}/h</td>
              <td><span class="status status-free">{{ lot.available }}</span></td>
              <td><span class="status status-taken">{{ lot.occupied }}</span></td>
              <td><router-link :to="`/admin/edit_lot/${lot.id}`" class="btn btn-secondary btn-sm">Edit</router-link></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </AppShell>
</template>

<style scoped>
.search { margin-bottom: 16px; }
.search-row { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 12px; }
.search-row .field + .field { margin-top: 0; }
.grow { flex: 1 1 240px; }
.notice { margin-bottom: 16px; }
</style>
