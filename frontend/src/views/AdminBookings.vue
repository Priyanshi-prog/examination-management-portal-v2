<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const slots = ref([]), bookings = ref([]), examiners = ref([]), q = ref(""), err = ref("");
const newExaminer = ref({}), newSlot = ref({});
async function loadSlots() { slots.value = await api("/admin/slots"); }
async function loadBookings() { bookings.value = await api("/admin/bookings?q=" + encodeURIComponent(q.value)); }
onMounted(async () => {
  examiners.value = (await api("/admin/examiners")).filter((x) => x.status === "Approved");
  loadSlots(); loadBookings();
});
async function changeExaminer(s) {
  err.value = "";
  try { await api("/admin/slots/" + s.id + "/examiner", "PUT", { examiner_id: newExaminer.value[s.id] }); loadSlots(); }
  catch (e) { err.value = e.message; }
}
async function reschedule(b) {
  err.value = "";
  try {
    await api("/admin/bookings/" + b.id + "/reschedule", "PUT", { slot_id: newSlot.value[b.id] });
    loadSlots(); loadBookings();
  } catch (e) { err.value = e.message; }
}
const options = (b) => slots.value.filter((s) => s.examination_id === b.examination_id && s.id !== b.slot_id && s.status === "Available");
</script>
<template>
  <NavBar />
  <div class="container">
    <div v-if="err" class="alert alert-danger">{{ err }}</div>
    <h3>All Examination Slots</h3>
    <div class="table-responsive"><table class="table table-striped table-sm">
      <thead><tr><th>ID</th><th>Exam</th><th>Date</th><th>Time</th><th>Seats</th><th>Status</th><th>Examiner</th><th>Change examiner</th></tr></thead>
      <tbody><tr v-for="s in slots" :key="s.id">
        <td>{{ s.id }}</td><td>{{ s.exam_name }}</td><td>{{ s.date }}</td><td>{{ s.start_time }}-{{ s.end_time }}</td>
        <td>{{ s.available_seats }}/{{ s.max_capacity }}</td><td>{{ s.status }}</td><td>{{ s.examiner_name }}</td>
        <td class="text-nowrap"><select v-model="newExaminer[s.id]" class="form-select form-select-sm d-inline w-auto">
          <option v-for="x in examiners" :key="x.id" :value="x.id">{{ x.name }}</option></select>
          <button class="btn btn-sm btn-outline-primary ms-1" @click="changeExaminer(s)">Change</button></td>
      </tr></tbody>
    </table></div>

    <h3 class="mt-5">All Bookings</h3>
    <input v-model="q" @input="loadBookings" class="form-control mb-3" placeholder="Search by student name, student ID or booking ID">
    <div class="table-responsive"><table class="table table-striped table-sm">
      <thead><tr><th>ID</th><th>Student</th><th>Exam</th><th>Date</th><th>Time</th><th>Examiner</th><th>Status</th><th>Marks</th><th>Reschedule</th></tr></thead>
      <tbody><tr v-for="b in bookings" :key="b.id">
        <td>{{ b.id }}</td><td>{{ b.student_name }} (#{{ b.student_id }})</td><td>{{ b.exam_name }}</td><td>{{ b.date }}</td>
        <td>{{ b.start_time }}</td><td>{{ b.examiner }}</td><td>{{ b.status }}</td><td>{{ b.marks }}</td>
        <td class="text-nowrap"><template v-if="b.status === 'Booked'">
          <select v-model="newSlot[b.id]" class="form-select form-select-sm d-inline w-auto">
            <option v-for="s in options(b)" :key="s.id" :value="s.id">{{ s.date }} {{ s.start_time }} ({{ s.examiner_name }})</option></select>
          <button class="btn btn-sm btn-outline-primary ms-1" @click="reschedule(b)">Move</button></template></td>
      </tr></tbody>
    </table></div>
  </div>
</template>