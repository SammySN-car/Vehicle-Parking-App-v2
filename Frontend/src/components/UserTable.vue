<script setup>
defineProps({ users: { type: Array, required: true } })
</script>

<template>
  <div class="table-wrap">
    <table class="table">
      <thead>
        <tr><th>ID</th><th>Name</th><th>Email</th><th>Address</th><th>Pincode</th></tr>
      </thead>
      <tbody>
        <tr v-for="user in users" :key="user.id">
          <td class="num">{{ user.id }}</td>
          <td><strong>{{ user.full_name }}</strong></td>
          <td>{{ user.email_id }}</td>
          <td class="muted">{{ user.address }}</td>
          <td class="num">{{ user.pincode }}</td>
        </tr>
      </tbody>
    </table>
  </div>
</template>
