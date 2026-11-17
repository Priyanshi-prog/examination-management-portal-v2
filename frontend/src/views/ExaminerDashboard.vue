<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";
const stats = ref({}), exams = ref([]);
onMounted(async () => { stats.value = await api("/examiner/dashboard"); exams.value = await api("/examiner/examinations"); });
</script>
<template>
  <NavBar />
  <div class="container">
    <h3>Examiner Dashboard</h3>
    <div class="row g-3 my-1">
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.assigned_examinations }}</h2>Assigned examinations</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.slots }}</h2>Slots created</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.students_booked }}</h2>Students booked</div></div>
      <div class="col-6 col-md-3"><div class="card text-center card-body"><h2>{{ stats.pending_evaluations }}</h2>Pending evaluations</div></div>
    </div>
    <h5 class="mt-4">My examinations</h5>
    <div class="table-responsive"><table class="table table-striped">
      <thead><tr><th>Name</th><th>Course</th><th>Type</th><th>Duration</th><th>Status</th><th>Slot creation window</th></tr></thead>
      <tbody><tr v-for="e in exams" :key="e.id"><td>{{ e.name }}</td><td>{{ e.course }}</td><td>{{ e.exam_type }}</td>
        <td>{{ e.duration_minutes }} min</td><td>{{ e.status }}</td><td>{{ e.slot_creation_start }} to {{ e.slot_creation_end }}</td></tr></tbody>
    </table></div>
  </div>
</template>