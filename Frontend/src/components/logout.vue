<script setup>
import { useRouter } from 'vue-router'
import { clearSession } from '@/session'

// Clear every key (the old version left the role and id behind) and go to sign-in.
clearSession()
useRouter().replace('/')
</script>

<template>
  <p class="notice" style="margin: 40px auto; max-width: 320px; text-align: center">Signing out…</p>
</template>
