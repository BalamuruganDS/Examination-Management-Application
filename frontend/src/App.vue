<template>
  <div v-if="checkingSession" class="text-center mt-5">
    Checking login...
  </div>

  <Login v-else-if="currentPage === 'login'" @show-register="currentPage = 'register'" @login-success="handleLogin" />

  <Register v-else-if="currentPage === 'register'" @show-login="currentPage = 'login'" />

  <AdminDashboard v-if="currentPage === 'admin'" :user="currentUser" :token="accessToken" @logout="logout" />

  

<ExaminerDashboard
  v-else-if="currentPage === 'examiner'"
  :user="currentUser"
  :token="accessToken"
  @logout="logout"
/>

  <StudentDashboard
  v-else-if="currentPage === 'student'"
  :user="currentUser"
  :token="accessToken"
  @logout="logout"
/>
</template>

<script>
import Login from "./components/Login.vue";
import Register from "./components/Register.vue";
import AdminDashboard from "./views/AdminDashboard.vue";
import ExaminerDashboard from "./views/ExaminerDashboard.vue";
import StudentDashboard from "./views/StudentDashboard.vue";
export default {
  name: "App",

  components: {
    Login,
    Register,
    AdminDashboard,
     ExaminerDashboard,
     StudentDashboard
  },

  data() {
    return {
      currentPage: "login",
      currentUser: null,
      accessToken: null,
      checkingSession: true
    };
  },

  async mounted() {
    await this.checkSession();
  },

  methods: {
    async checkSession() {
      const token = sessionStorage.getItem("access_token");

      if (!token) {
        this.checkingSession = false;
        return;
      }

      try {
        const response = await fetch("http://localhost:5000/api/me", {
          headers: {
            Authorization: `Bearer ${token}`
          }
        });

        if (!response.ok) {
          sessionStorage.removeItem("access_token");
          return;
        }

        const data = await response.json();

        this.accessToken = token;
        this.handleLogin({
          user: data.user,
          access_token: token
        });

      } catch (error) {
        console.error("Authentication check failed:", error);
      } finally {
        this.checkingSession = false;
      }
    },

    handleLogin(loginData) {
      this.currentUser = loginData.user;
      this.accessToken = loginData.access_token;

      sessionStorage.setItem(
        "access_token",
        this.accessToken
      );

      if (this.currentUser.role === "Admin") {
        this.currentPage = "admin";
      } else if (this.currentUser.role === "Examiner") {
        this.currentPage = "examiner";
      } else if (this.currentUser.role === "Student") {
        this.currentPage = "student";
      } else {
        this.logout();
      }
    },

    async logout() {
      try {
        if (this.accessToken) {
          await fetch("http://localhost:5000/api/logout", {
            method: "POST",
            headers: {
              Authorization: `Bearer ${this.accessToken}`
            }
          });
        }
      } catch (error) {
        console.error("Logout request failed:", error);
      }

      sessionStorage.removeItem("access_token");

      this.currentUser = null;
      this.accessToken = null;
      this.currentPage = "login";
    }
  }
};
</script>
