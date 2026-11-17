<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const courses = ref([]), q = ref(""), err = ref("");
const blank = { id: null, code: "", name: "", description: "", status: "Active" };
const form = ref({ ...blank });
async function load() { courses.value = await api("/admin/courses?q=" + encodeURIComponent(q.value)); }
async function save() {
  err.value = "";
  try {
    if (form.value.id) await api("/admin/courses/" + form.value.id, "PUT", form.value);
    else await api("/admin/courses", "POST", form.value);
    form.value = { ...blank }; load();
  } catch (e) { err.value = e.message; }
}
async function remove(c) {
  if (!confirm("Delete " + c.name + "?")) return;
  try { await api("/admin/courses/" + c.id, "DELETE"); load(); } catch (e) { err.value = e.message; }
}
onMounted(load);
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Courses</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div class="row g-2 mb-3">
      <div class="col-md-2"><input v-model="form.code" class="form-control" placeholder="Code" required></div>
      <div class="col-md-3"><input v-model="form.name" class="form-control" placeholder="Name" required></div>
      <div class="col-md-4"><input v-model="form.description" class="form-control" placeholder="Description"></div>
      <div class="col-md-1"><select v-model="form.status" class="form-select"><option>Active</option><option>Inactive</option></select></div>
      <div class="col-md-2"><button class="btn btn-primary w-100" @click="save">{{ form.id ? "Update" : "Add" }}</button></div>
    </div>
    <input v-model="q" @input="load" class="form-control mb-3" placeholder="Search by name or code">
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>ID</th><th>Code</th><th>Name</th><th>Description</th><th>Status</th><th></th></tr></thead>
      <tbody><tr v-for="c in courses" :key="c.id">
        <td>{{ c.id }}</td><td>{{ c.code }}</td><td>{{ c.name }}</td><td>{{ c.description }}</td><td>{{ c.status }}</td>
        <td class="text-nowrap"><button class="btn btn-sm btn-outline-primary me-1" @click="form = { ...c }">Edit</button>
        <button class="btn btn-sm btn-outline-danger" @click="remove(c)">Delete</button></td>
      </tr></tbody>
    </table></div>
  </div>
</template>