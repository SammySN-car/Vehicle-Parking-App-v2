<script setup>
import { useRouter } from 'vue-router'
import { clearSession } from '@/session'

clearSession()
useRouter().replace('/')
</script>

<template>
  <p class="notice" style="margin: 40px auto; max-width: 320px; text-align: center">Signing out…</p>
</template>
