<script setup>
import { onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/api'

// Kept for old links: starts the export, then the dashboard shows its progress.
const router = useRouter()
onMounted(async () => {
  try {
    const { data } = await api.get('/user/export_csv')
    localStorage.setItem('file_name', data.file_name)
  } catch {
    /* the dashboard offers a retry */
  }
  router.replace('/user/home')
})
</script>

<template>
  <p class="notice" style="margin: 40px auto; max-width: 320px; text-align: center">Starting your export…</p>
</template>
