<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const p = ref({ full_name: "", email: "", phone: "", password: "" }), msg = ref(""), err = ref("");
onMounted(async () => { p.value = { ...(await api("/student/profile")), password: "" }; });
async function save() {
  msg.value = ""; err.value = "";
  try { await api("/student/profile", "PUT", p.value); msg.value = "Profile updated"; p.value.password = ""; }
  catch (e) { err.value = e.message; }
}
</script>
<template>
  <NavBar />
  <div class="container" style="max-width: 480px">
    <h3>My Profile</h3>
    <div v-if="msg" class="alert alert-success">{{ msg }}</div>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <label class="form-label">Email</label><input :value="p.email" class="form-control mb-2" disabled>
    <label class="form-label">Full name</label><input v-model="p.full_name" class="form-control mb-2">
    <label class="form-label">Phone</label><input v-model="p.phone" class="form-control mb-2">
    <label class="form-label">New password (leave blank to keep)</label><input v-model="p.password" type="password" class="form-control mb-3">
    <button class="btn btn-primary" @click="save">Save</button>
  </div>
</template>