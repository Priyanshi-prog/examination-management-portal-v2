<script setup>
import { useRouter } from "vue-router";
import { getUser, logout } from "../api";

const router = useRouter();
const user = getUser();
const menus = {
  admin: [["Dashboard", "/admin"], ["Courses", "/admin/courses"], ["Examinations", "/admin/exams"],
          ["Examiners & Students", "/admin/examiners"], ["Slots & Bookings", "/admin/bookings"]],
  examiner: [["Dashboard", "/examiner"], ["My Slots", "/examiner/slots"],
             ["Students & Evaluation", "/examiner/students"]],
  student: [["Dashboard", "/student"], ["Examinations", "/student/exams"],
            ["My Bookings", "/student/bookings"], ["Profile", "/student/profile"]],
};
function doLogout() { logout(); router.push("/login"); }
</script>

<template>
  <nav class="navbar navbar-expand-md navbar-dark bg-dark px-3 mb-4">
    <span class="navbar-brand">Examination Management Portal</span>
    <div class="navbar-nav me-auto flex-wrap">
      <router-link v-for="m in menus[user.role]" :key="m[1]" :to="m[1]" class="nav-link">{{ m[0] }}</router-link>
    </div>
    <span class="text-light me-3">{{ user.full_name }}</span>
    <button class="btn btn-sm btn-outline-light" @click="doLogout">Logout</button>
  </nav>
</template>