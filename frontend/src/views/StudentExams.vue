<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const exams = ref([]), q = ref(""), type = ref(""), err = ref(""), ok = ref("");
const slots = ref([]), openExam = ref(null);
async function load() {
  exams.value = await api("/student/examinations?q=" + encodeURIComponent(q.value) + "&type=" + encodeURIComponent(type.value));
}
onMounted(load);
async function showSlots(e) { openExam.value = e; slots.value = await api("/student/examinations/" + e.id + "/slots"); }
async function book(s) {
  err.value = ""; ok.value = "";
  try { await api("/student/bookings", "POST", { slot_id: s.id }); ok.value = "Slot booked!"; openExam.value = null; load(); }
  catch (e) { err.value = e.message; }
}
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Available Examinations</h3>
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <div v-if="ok" class="alert alert-success">{{ ok }}</div>
    <div class="row g-2 mb-3">
      <div class="col-md-8"><input v-model="q" @input="load" class="form-control" placeholder="Search by name"></div>
      <div class="col-md-4"><select v-model="type" @change="load" class="form-select">
        <option value="">All types</option><option>Viva</option><option>Practical</option><option>Project Demo</option><option>Assessment</option></select></div>
    </div>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>Name</th><th>Course</th><th>Type</th><th>Duration</th><th>Booking window</th><th>Status</th><th></th></tr></thead>
      <tbody><tr v-for="e in exams" :key="e.id">
        <td>{{ e.name }}<div class="small text-muted">{{ e.instructions }}</div></td><td>{{ e.course }}</td><td>{{ e.exam_type }}</td>
        <td>{{ e.duration_minutes }} min</td><td>{{ e.booking_start }} to {{ e.booking_end }}</td><td>{{ e.status }}</td>
        <td><span v-if="e.already_booked" class="badge bg-success">Booked</span>
          <span v-else-if="e.status !== 'Booking Open'" class="badge bg-secondary">Booking not open</span>
          <button v-else class="btn btn-sm btn-primary" @click="showSlots(e)">View slots</button></td>
      </tr></tbody>
    </table></div>

    <div v-if="openExam" class="card card-body mt-3">
      <h5>Slots for {{ openExam.name }}</h5>
      <p v-if="!slots.length" class="text-muted">No available slots.</p>
      <table v-else class="table table-sm"><thead><tr><th>Date</th><th>Time</th><th>Examiner</th><th>Seats left</th><th></th></tr></thead>
        <tbody><tr v-for="s in slots" :key="s.id"><td>{{ s.date }}</td><td>{{ s.start_time }}-{{ s.end_time }}</td><td>{{ s.examiner_name }}</td>
          <td>{{ s.available_seats }}</td><td><button class="btn btn-sm btn-success" @click="book(s)">Book</button></td></tr></tbody></table>
    </div>
  </div>
</template>