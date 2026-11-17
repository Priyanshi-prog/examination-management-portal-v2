
<script setup>
import { ref, onMounted } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";

const slots = ref([]);
const bookings = ref([]);
const examiners = ref([]);

const q = ref("");
const err = ref("");
const success = ref("");
const loading = ref(false);

const newExaminer = ref({});
const newSlot = ref({});

async function loadSlots() {
  slots.value = await api("/admin/slots");
}

async function loadBookings() {
  loading.value = true;

  try {
    bookings.value = await api(
      "/admin/bookings?q=" + encodeURIComponent(q.value)
    );
  } catch (e) {
    err.value = e.message || "Unable to load bookings.";
  } finally {
    loading.value = false;
  }
}

onMounted(async () => {
  try {
    examiners.value = (await api("/admin/examiners"))
      .filter((x) => x.status === "Approved");

    await loadSlots();
    await loadBookings();
  } catch (e) {
    err.value = e.message || "Unable to load page data.";
  }
});

// Find available replacement slots for the same examination
function options(b) {
  return slots.value.filter(
    (s) =>
      s.examination_id === b.examination_id &&
      s.id !== b.slot_id &&
      s.status === "Available" &&
      s.available_seats > 0
  );
}

// Change examiner assigned to a slot
async function changeExaminer(s) {
  err.value = "";
  success.value = "";

  const examinerId = newExaminer.value[s.id];

  if (!examinerId) {
    err.value = "Please select an examiner first.";
    return;
  }

  try {
    await api(
      "/admin/slots/" + s.id + "/examiner",
      "PUT",
      { examiner_id: examinerId }
    );

    success.value = "Examiner changed successfully.";
    await loadSlots();

  } catch (e) {
    err.value = e.message || "Unable to change examiner.";
  }
}

// Reschedule booking
async function reschedule(b) {
  err.value = "";
  success.value = "";

  const slotId = newSlot.value[b.id];

  if (!slotId) {
    err.value = "Please select an available replacement slot.";
    return;
  }

  try {
    await api(
      "/admin/bookings/" + b.id + "/reschedule",
      "PUT",
      { slot_id: slotId }
    );

    success.value =
      "Booking #" + b.id + " rescheduled successfully.";

    delete newSlot.value[b.id];

    await loadSlots();
    await loadBookings();

  } catch (e) {
    err.value = e.message || "Unable to reschedule booking.";
  }
}
</script>

<template>
  <NavBar />

  <div class="container py-4">

    <!-- Page heading -->
    <div class="mb-4">
      <h2 class="fw-bold">Slots & Bookings Management</h2>
      <p class="text-muted">
        Manage examination slots, assign examiners and reschedule student bookings.
      </p>
    </div>

    <!-- Alerts -->
    <div v-if="err" class="alert alert-danger">
      {{ err }}
      <button
        class="btn-close float-end"
        @click="err = ''"
      ></button>
    </div>

    <div v-if="success" class="alert alert-success">
      {{ success }}
      <button
        class="btn-close float-end"
        @click="success = ''"
      ></button>
    </div>

    <!-- Examination Slots -->
    <div class="card shadow-sm mb-5">

      <div class="card-body">

        <h4 class="fw-bold mb-1">Examination Slots</h4>

        <p class="text-muted small mb-4">
          View slot availability and manage assigned examiners.
        </p>

        <div v-if="slots.length === 0" class="alert alert-info">
          No examination slots have been created yet.
        </div>

        <div v-else class="table-responsive">

          <table class="table table-hover align-middle">

            <thead class="table-light">
              <tr>
                <th>Slot ID</th>
                <th>Examination</th>
                <th>Date</th>
                <th>Time</th>
                <th>Seat Availability</th>
                <th>Status</th>
                <th>Assigned Examiner</th>
                <th>Change Examiner</th>
              </tr>
            </thead>

            <tbody>

              <tr v-for="s in slots" :key="s.id">

                <td>{{ s.id }}</td>

                <td class="fw-semibold">
                  {{ s.exam_name }}
                </td>

                <td>{{ s.date }}</td>

                <td>
                  {{ s.start_time }} - {{ s.end_time }}
                </td>

                <td>
                  <span class="fw-semibold">
                    {{ s.available_seats }} / {{ s.max_capacity }}
                  </span>
                  <div class="small text-muted">
                    Available / Total seats
                  </div>
                </td>

                <td>
                  <span
                    class="badge"
                    :class="{
                      'bg-success': s.status === 'Available',
                      'bg-danger': s.status === 'Full',
                      'bg-secondary': s.status !== 'Available' && s.status !== 'Full'
                    }"
                  >
                    {{ s.status }}
                  </span>
                </td>

                <td>{{ s.examiner_name || "Not assigned" }}</td>

                <td style="min-width: 230px;">

                  <div v-if="examiners.length">

                    <select
                      v-model="newExaminer[s.id]"
                      class="form-select form-select-sm mb-2"
                    >
                      <option value="" disabled>
                        Select examiner
                      </option>

                      <option
                        v-for="x in examiners"
                        :key="x.id"
                        :value="x.id"
                      >
                        {{ x.name }}
                      </option>

                    </select>

                    <button
                      class="btn btn-sm btn-outline-primary"
                      :disabled="!newExaminer[s.id]"
                      @click="changeExaminer(s)"
                    >
                      Update Examiner
                    </button>

                  </div>

                  <span v-else class="text-muted small">
                    No approved examiners available.
                  </span>

                </td>

              </tr>

            </tbody>

          </table>

        </div>

      </div>
    </div>

    <!-- Student Bookings -->
    <div class="card shadow-sm">

      <div class="card-body">

        <h4 class="fw-bold mb-1">Student Bookings</h4>

        <p class="text-muted small mb-4">
          View student bookings and move students to another available slot.
        </p>

        <!-- Search -->
        <div class="mb-3">

          <label class="form-label fw-semibold">
            Search bookings
          </label>

          <input
            v-model="q"
            @input="loadBookings"
            class="form-control"
            placeholder="Search by student name, student ID or booking ID..."
          />

        </div>

        <div v-if="loading" class="text-muted py-3">
          Loading bookings...
        </div>

        <div
          v-else-if="bookings.length === 0"
          class="alert alert-info"
        >
          No bookings found.
        </div>

        <div v-else class="table-responsive">

          <table class="table table-hover align-middle">

            <thead class="table-light">

              <tr>
                <th>Booking ID</th>
                <th>Student</th>
                <th>Examination</th>
                <th>Date</th>
                <th>Time</th>
                <th>Examiner</th>
                <th>Status</th>
                <th>Marks</th>
                <th style="min-width: 260px;">
                  Reschedule Booking
                </th>
              </tr>

            </thead>

            <tbody>

              <tr v-for="b in bookings" :key="b.id">

                <td>{{ b.id }}</td>

                <td>
                  <strong>{{ b.student_name }}</strong>
                  <div class="small text-muted">
                    Student ID: {{ b.student_id }}
                  </div>
                </td>

                <td>{{ b.exam_name }}</td>

                <td>{{ b.date }}</td>

                <td>{{ b.start_time }}</td>

                <td>{{ b.examiner || "Not assigned" }}</td>

                <td>
                  <span
                    class="badge"
                    :class="b.status === 'Booked'
                      ? 'bg-success'
                      : 'bg-secondary'"
                  >
                    {{ b.status }}
                  </span>
                </td>

                <td>
                  {{ b.marks ?? "Not evaluated" }}
                </td>

                <td>

                  <template v-if="b.status === 'Booked'">

                    <!-- Available replacement slots -->
                    <template v-if="options(b).length > 0">

                      <label class="form-label small fw-semibold">
                        Choose replacement slot
                      </label>

                      <select
                        v-model.number="newSlot[b.id]"
                        class="form-select form-select-sm mb-2"
                      >

                        <option :value="null" disabled>
                          Select a date and time
                        </option>

                        <option
                          v-for="s in options(b)"
                          :key="s.id"
                          :value="s.id"
                        >
                          {{ s.date }} | {{ s.start_time }}
                          | {{ s.examiner_name }}
                          | {{ s.available_seats }} seats left
                        </option>

                      </select>

                      <button
                        class="btn btn-sm btn-primary"
                        :disabled="!newSlot[b.id]"
                        @click="reschedule(b)"
                      >
                        Move Booking
                      </button>

                    </template>

                    <!-- No available replacement slots -->
                    <div v-else>

                      <span class="text-muted small d-block mb-1">
                        No alternative slots available.
                      </span>

                      <span class="text-danger small">
                        Create another available slot for this examination
                        before rescheduling.
                      </span>

                    </div>

                  </template>

                  <span v-else class="text-muted small">
                    Rescheduling unavailable.
                  </span>

                </td>

              </tr>

            </tbody>

          </table>

        </div>

      </div>
    </div>

  </div>
</template>
