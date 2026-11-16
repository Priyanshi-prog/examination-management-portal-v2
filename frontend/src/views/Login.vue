<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api, saveLogin } from "../api";

const router = useRouter();
const email = ref("");
const password = ref("");
const error = ref("");

async function login() {
  error.value = "";
  try {
    const res = await api("/auth/login", "POST", {
      email: email.value,
      password: password.value,
    });
    saveLogin(res.token, res.user);
    router.push(res.dashboard);
  } catch (e) {
    error.value = e.message;
  }
}
</script>

<template>
  <div class="container" style="max-width: 420px; margin-top: 80px">
    <h3 class="mb-3 text-center">Examination Portal Login</h3>
    <div v-if="error" class="alert alert-danger">{{ error }}</div>
    <div class="mb-3">
      <label class="form-label">Email</label>
      <input v-model="email" type="email" class="form-control" />
    </div>
    <div class="mb-3">
      <label class="form-label">Password</label>
      <input v-model="password" type="password" class="form-control"
             @keyup.enter="login" />
    </div>
    <button class="btn btn-primary w-100" @click="login">Login</button>
    <p class="mt-3 text-center">
      New student? <router-link to="/register">Register here</router-link>
    </p>
  </div>
</template>