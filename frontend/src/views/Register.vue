<script setup>
import { ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";

const router = useRouter();
const full_name = ref("");
const email = ref("");
const phone = ref("");
const password = ref("");
const error = ref("");

async function register() {
  error.value = "";
  try {
    await api("/auth/register", "POST", {
      full_name: full_name.value,
      email: email.value,
      phone: phone.value,
      password: password.value,
    });
    router.push("/login");
  } catch (e) {
    error.value = e.message;
  }
}
</script>

<template>
  <div class="auth-bg">
    <div class="card auth-card p-4">
      <h3 class="mb-3 text-center">Student Registration</h3>
      <div v-if="error" class="alert alert-danger">{{ error }}</div>
      <div class="mb-3">
        <label class="form-label">Full name</label>
        <input v-model="full_name" class="form-control" />
      </div>
      <div class="mb-3">
        <label class="form-label">Email</label>
        <input v-model="email" type="email" class="form-control" />
      </div>
      <div class="mb-3">
        <label class="form-label">Phone number</label>
        <input v-model="phone" type="tel" class="form-control" placeholder="10-digit mobile number" />
      </div>
      <div class="mb-3">
        <label class="form-label">Password (min 6 characters)</label>
        <input v-model="password" type="password" class="form-control" />
      </div>
      <button class="btn btn-success w-100" @click="register">Register</button>
      <p class="mt-3 text-center mb-0">
        Already registered? <router-link to="/login">Login</router-link>
      </p>
    </div>
  </div>
</template>