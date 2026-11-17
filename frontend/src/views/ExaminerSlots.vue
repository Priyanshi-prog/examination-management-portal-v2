
<script setup>
import { ref, onMounted, computed } from "vue";
import { api } from "../api";
import NavBar from "../components/NavBar.vue";

const exams = ref([]);
const slots = ref([]);
const err = ref("");
const success = ref("");

const blank = {
  id: null,
  examination_id: "",
  date: "",
  start_time: "",
  end_time: "",
  max_capacity: 1,
  meeting_link: ""
};

const form = ref({ ...blank });

const selectedExam = computed(() =>
  exams.value.find(e => e.id === form.value.examination_id)
);

async function load() {
  try {
    slots.value = await api("/examiner/slots");
  } catch (e) {
    err.value = e.message;
  }
}

onMounted(async () => {
  try {
    exams.value = await api("/examiner/examinations");
    await load();
  } catch (e) {
    err.value = e.message;
  }
});

function resetForm() {
  form.value = { ...blank };
  err.value = "";
  success.value = "";
}

async function save() {
  err.value = "";
  success.value = "";

  if (!form.value.examination_id) {
    err.value = "Please select an examination.";
    return;
  }

  if (!form.value.date || !form.value.start_time || !form.value.end_time) {
    err.value = "Please select the examination date and start/end times.";
    return;
  }

  if (form.value.start_time >= form.value.end_time) {
    err.value = "End time must be later than start time.";
    return;
  }

  if (Number(form.value.max_capacity) < 1) {
    err.value = "Student capacity must be at least 1.";
    return;
  }

  try {
    if (form.value.id) {
      await api(
        "/examiner/slots/" + form.value.id,
        "PUT",
        form.value
      );
      success.value = "Examination slot updated successfully.";
    } else {
      await api("/examiner/slots", "POST", form.value);
      success.value = "Examination slot created successfully.";
    }

    resetForm();
    await load();
  } catch (e) {
    err.value = e.message;
  }
}

async function remove(s) {
  if (!confirm("Are you sure you want to remove this slot?")) return;

  err.value = "";
  success.value = "";

  try {
    await api("/examiner/slots/" + s.id, "DELETE");
    success.value = "Slot removed successfully.";
    await load();
  } catch (e) {
    err.value = e.message;
  }
}

function edit(s) {
  err.value = "";
  success.value = "";

  form.value = {
    ...s,
    examination_id: s.examination_id,
    max_capacity: Number(s.max_capacity),
    meeting_link: s.meeting_link || ""
  };

  window.scrollTo({ top: 0, behavior: "smooth" });
}
</script>

<template>
  <NavBar />

  <div class="container py-4">

    <h2 class="mb-4">My Examination Slots</h2>

    <div v-if="err" class="alert alert-danger">
      {{ err }}
    </div>

    <div v-if="success" class="alert alert-success">
      {{ success }}
    </div>

    <!-- Create / Edit Slot -->
    <div class="card shadow-sm mb-4">
      <div class="card-body">

        <h4 class="mb-3">
          {{ form.id ? "Edit Examination Slot" : "Create New Slot" }}
        </h4>

        <div class="row g-3">

          <!-- Examination -->
          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Select Examination *
            </label>

            <select
              v-model.number="form.examination_id"
              class="form-select"
              :disabled="!!form.id"
            >
              <option value="">Choose an examination</option>

              <option
                v-for="e in exams"
                :key="e.id"
                :value="e.id"
              >
                {{ e.name }} - {{ e.course }}
              </option>
            </select>
          </div>

          <!-- Examination window -->
          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Slot Creation Window
            </label>

            <div class="form-control bg-light">
              <template v-if="selectedExam">
                {{ selectedExam.slot_creation_start }}
                to
                {{ selectedExam.slot_creation_end }}
              </template>

              <span v-else class="text-muted">
                Select an examination first
              </span>
            </div>
          </div>

          <!-- Date -->
          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Examination Date *
            </label>

            <input
              v-model="form.date"
              type="date"
              class="form-control"
            />
          </div>

          <!-- Start time -->
          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Slot Start Time *
            </label>

            <input
              v-model="form.start_time"
              type="time"
              class="form-control"
            />
          </div>

          <!-- End time -->
          <div class="col-md-4">
            <label class="form-label fw-semibold">
              Slot End Time *
            </label>

            <input
              v-model="form.end_time"
              type="time"
              class="form-control"
            />
          </div>

          <!-- Capacity -->
          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Maximum Students Allowed *
            </label>

            <input
              v-model.number="form.max_capacity"
              type="number"
              min="1"
              class="form-control"
              placeholder="Enter number of students"
            />

            <small class="text-muted">
              Number of students who can book this particular slot.
              For example, 5 means a maximum of 5 students can book
              this time slot.
            </small>
          </div>

          <!-- Meeting link -->
          <div class="col-md-6">
            <label class="form-label fw-semibold">
              Online Meeting Link (Optional)
            </label>

            <input
              v-model="form.meeting_link"
              type="url"
              class="form-control"
              placeholder="Enter Google Meet / Zoom link"
            />
          </div>

          <!-- Buttons -->
          <div class="col-12">

            <button
              class="btn btn-primary me-2"
              @click="save"
            >
              {{ form.id ? "Update Slot" : "Create Slot" }}
            </button>

            <button
              v-if="form.id"
              class="btn btn-outline-secondary"
              @click="resetForm"
            >
              Cancel Edit
            </button>

          </div>

        </div>
      </div>
    </div>

    <!-- Existing slots -->
    <div class="card shadow-sm">
      <div class="card-body">

        <h4 class="mb-3">My Created Slots</h4>

        <div class="table-responsive">
          <table class="table table-striped table-hover">

            <thead>
              <tr>
                <th>Slot ID</th>
                <th>Examination</th>
                <th>Examination Date</th>
                <th>Time</th>
                <th>Students Booked</th>
                <th>Availability</th>
                <th>Actions</th>
              </tr>
            </thead>

            <tbody>

              <tr v-for="s in slots" :key="s.id">

                <td>{{ s.id }}</td>

                <td>{{ s.exam_name }}</td>

                <td>{{ s.date }}</td>

                <td>
                  {{ s.start_time }} - {{ s.end_time }}
                </td>

                <td>
                  {{ s.max_capacity - s.available_seats }}
                  / {{ s.max_capacity }}
                </td>

                <td>
                  <span
                    class="badge"
                    :class="s.available_seats > 0
                      ? 'bg-success'
                      : 'bg-danger'"
                  >
                    {{ s.available_seats > 0 ? "Available" : "Full" }}
                  </span>
                </td>

                <td class="text-nowrap">

                  <button
                    class="btn btn-sm btn-outline-primary me-1"
                    @click="edit(s)"
                  >
                    Edit
                  </button>

                  <button
                    class="btn btn-sm btn-outline-danger"
                    @click="remove(s)"
                  >
                    Remove
                  </button>

                </td>

              </tr>

              <tr v-if="slots.length === 0">
                <td colspan="7" class="text-center text-muted py-4">
                  No examination slots created yet.
                </td>
              </tr>

            </tbody>
          </table>
        </div>

      </div>
    </div>

  </div>
</template>
