
<template>
  <div v-if="checkingSession" class="text-center mt-5">
    Checking login...
  </div>

  <Login
    v-else-if="currentPage === 'login'"
    @show-register="currentPage = 'register'"
    @login-success="handleLogin"
  />

  <Register
    v-else-if="currentPage === 'register'"
    @show-login="currentPage = 'login'"
  />

  <AdminDashboard
  v-if="currentPage === 'admin'"
  :user="currentUser"
  @logout="logout"
/>

<div v-else-if="currentPage === 'examiner'">
  Examiner Dashboard Coming Soon
  <button class="btn btn-danger" @click="logout">
    Logout
  </button>
</div>

<div v-else-if="currentPage === 'student'">
  Student Dashboard Coming Soon
  <button class="btn btn-danger" @click="logout">
    Logout
  </button>
</div>
</template>

<script>
import Login from "./components/Login.vue";
import Register from "./components/Register.vue";
import AdminDashboard from "./views/AdminDashboard.vue";
export default {
  name: "App",

  components: {
    Login,
    Register,
    AdminDashboard
  },

  data() {
    return {
      currentPage: "login",
      currentUser: null,
      checkingSession: true
    };
  },

  async mounted() {
    await this.checkSession();
  },

  methods: {
    async checkSession() {
      try {
        const response = await fetch("http://localhost:5000/api/me", {
          credentials: "include"
        });

        if (response.ok) {
          const data = await response.json();
          this.handleLogin(data.user);
        }
      } catch (error) {
        console.error("Session check failed:", error);
      } finally {
        this.checkingSession = false;
      }
    },

    handleLogin(user) {
      this.currentUser = user;

      if (user.role === "Admin") {
        this.currentPage = "admin";
      } else if (user.role === "Examiner") {
        this.currentPage = "examiner";
      } else if (user.role === "Student") {
        this.currentPage = "student";
      } else {
        this.currentUser = null;
        this.currentPage = "login";
      }
    },

    async logout() {
      try {
        await fetch("http://localhost:5000/api/logout", {
          method: "POST",
          credentials: "include"
        });
      } catch (error) {
        console.error("Logout failed:", error);
      }

      this.currentUser = null;
      this.currentPage = "login";
    }
  }
};
</script>
