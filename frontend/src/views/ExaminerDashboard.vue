<script setup>
import { useRouter } from "vue-router";
import { getUser, logout } from "../api";

const router = useRouter();
const user = getUser();

function doLogout() {
  logout();
  router.push("/login");
}
</script>

<template>
  <div class="container mt-5">
    <h3>Examiner Dashboard</h3>
    <p>Welcome, {{ user.full_name }}</p>
    <button class="btn btn-outline-danger" @click="doLogout">Logout</button>
  </div>
</template>