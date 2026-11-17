<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const examiners = ref([]), students = ref([]), q = ref(""), sq = ref(""), err = ref("");
const blank = { full_name: "", email: "", password: "", department: "" };
const form = ref({ ...blank });
async function loadEx() { examiners.value = await api("/admin/examiners?q=" + encodeURIComponent(q.value)); }
async function loadSt() { students.value = await api("/admin/students?q=" + encodeURIComponent(sq.value)); }
async function add() {
  err.value = "";
  try { await api("/admin/examiners", "POST", form.value); form.value = { ...blank }; loadEx(); }
  catch (e) { err.value = e.message; }
}
async function setStatus(p, status) { await api("/admin/examiners/" + p.id + "/status", "PUT", { status }); loadEx(); }
onMounted(() => { loadEx(); loadSt(); });
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Examiners</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div class="row g-2 mb-3">
      <div class="col-md-3"><input v-model="form.full_name" class="form-control" placeholder="Full name"></div>
      <div class="col-md-3"><input v-model="form.email" type="email" class="form-control" placeholder="Email"></div>
      <div class="col-md-2"><input v-model="form.password" class="form-control" placeholder="Password"></div>
      <div class="col-md-2"><input v-model="form.department" class="form-control" placeholder="Department"></div>
      <div class="col-md-2"><button class="btn btn-primary w-100" @click="add">Add examiner</button></div>
    </div>
    <input v-model="q" @input="loadEx" class="form-control mb-3" placeholder="Search examiners by name, email or ID">
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Dept</th><th>Status</th><th></th></tr></thead>
      <tbody><tr v-for="p in examiners" :key="p.id">
        <td>{{ p.id }}</td><td>{{ p.name }}</td><td>{{ p.email }}</td><td>{{ p.department }}</td><td>{{ p.status }}</td>
        <td class="text-nowrap">
          <button v-if="p.status !== 'Approved'" class="btn btn-sm btn-success me-1" @click="setStatus(p, 'Approved')">Approve</button>
          <button v-if="p.status !== 'Deactivated'" class="btn btn-sm btn-outline-danger" @click="setStatus(p, 'Deactivated')">Deactivate</button>
        </td></tr></tbody>
    </table></div>

    <h3 class="mt-5">Students</h3>
    <input v-model="sq" @input="loadSt" class="form-control mb-3" placeholder="Search students by name, email or ID">
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>ID</th><th>Name</th><th>Email</th><th>Phone</th></tr></thead>
      <tbody><tr v-for="s in students" :key="s.id"><td>{{ s.id }}</td><td>{{ s.name }}</td><td>{{ s.email }}</td><td>{{ s.phone }}</td></tr></tbody>
    </table></div>
  </div>
</template>