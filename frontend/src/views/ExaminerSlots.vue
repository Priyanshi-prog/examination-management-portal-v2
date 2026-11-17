<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const exams = ref([]), slots = ref([]), err = ref("");
const blank = { id: null, examination_id: "", date: "", start_time: "", end_time: "", max_capacity: 1, meeting_link: "" };
const form = ref({ ...blank });
async function load() { slots.value = await api("/examiner/slots"); }
onMounted(async () => { exams.value = await api("/examiner/examinations"); load(); });
async function save() {
  err.value = "";
  try {
    if (form.value.id) await api("/examiner/slots/" + form.value.id, "PUT", form.value);
    else await api("/examiner/slots", "POST", form.value);
    form.value = { ...blank }; load();
  } catch (e) { err.value = e.message; }
}
async function remove(s) {
  err.value = "";
  try { await api("/examiner/slots/" + s.id, "DELETE"); load(); } catch (e) { err.value = e.message; }
}
function edit(s) { form.value = { ...s, meeting_link: s.meeting_link || "" }; }
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>My Examination Slots</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div class="row g-2 mb-4">
      <div class="col-md-3"><select v-model.number="form.examination_id" class="form-select" :disabled="!!form.id">
        <option value="">Examination...</option><option v-for="e in exams" :key="e.id" :value="e.id">{{ e.name }}</option></select></div>
      <div class="col-md-2"><input v-model="form.date" type="date" class="form-control"></div>
      <div class="col-md-2"><input v-model="form.start_time" type="time" class="form-control"></div>
      <div class="col-md-2"><input v-model="form.end_time" type="time" class="form-control"></div>
      <div class="col-md-1"><input v-model="form.max_capacity" type="number" min="1" class="form-control" title="Capacity"></div>
      <div class="col-md-2"><button class="btn btn-primary w-100" @click="save">{{ form.id ? "Update" : "Create" }} slot</button></div>
      <div class="col-12"><input v-model="form.meeting_link" class="form-control" placeholder="Meeting link (optional)"></div>
    </div>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>ID</th><th>Exam</th><th>Date</th><th>Time</th><th>Seats</th><th>Status</th><th></th></tr></thead>
      <tbody><tr v-for="s in slots" :key="s.id">
        <td>{{ s.id }}</td><td>{{ s.exam_name }}</td><td>{{ s.date }}</td><td>{{ s.start_time }}-{{ s.end_time }}</td>
        <td>{{ s.available_seats }}/{{ s.max_capacity }}</td><td>{{ s.status }}</td>
        <td class="text-nowrap"><button class="btn btn-sm btn-outline-primary me-1" @click="edit(s)">Edit</button>
          <button class="btn btn-sm btn-outline-danger" @click="remove(s)">Remove</button></td>
      </tr></tbody>
    </table></div>
  </div>
</template>