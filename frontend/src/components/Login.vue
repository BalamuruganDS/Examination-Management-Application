<template>
  <div class="auth-container">
    <div class="auth-card">
      <h2 class="text-center mb-2">Welcome Back</h2>
      <p class="text-center text-muted mb-4">
        Sign in to the Examination Management Portal
      </p>

      <form @submit.prevent="login">
        <div class="mb-3">
          <label for="email" class="form-label">Email Address</label>
          <input id="email" v-model="email" type="email" class="form-control" placeholder="Enter your email" required />
        </div>

        <div class="mb-3">
    <label class="form-label">Password</label>

    <div class="input-group">
        <input
            :type="showPassword ? 'text' : 'password'"
            class="form-control"
            v-model="password"
            placeholder="Enter your password"
            required
        >

        <button
            type="button"
            class="btn btn-outline-secondary"
            @click="showPassword = !showPassword"
        >
            <i :class="showPassword ? 'bi bi-eye-slash' : 'bi bi-eye'"></i>
        </button>
    </div>
</div>

        <p v-if="errorMessage" class="text-danger">
          {{ errorMessage }}
        </p>

        <button type="submit" class="btn btn-primary w-100" :disabled="loading">
          {{ loading ? "Signing in..." : "Login" }}
        </button>
      </form>

      <p class="text-center mt-4 mb-0">
        Don't have an account?
        <button class="auth-link" type="button" @click="$emit('show-register')">
          Register
        </button>
      </p>
    </div>
  </div>
</template>

<script>
export default {
  name: "Login",

  emits: ["show-register", "login-success"],

  data() {
    return {
      email: "",
      password: "",
      errorMessage: "",
      loading: false,
      showPassword: false
    };
  },

  methods: {
    async login() {
      this.errorMessage = "";
      this.loading = true;

      try {
        const response = await fetch("http://localhost:5000/api/login", {
          method: "POST",
          headers: {
            "Content-Type": "application/json"
          },
          body: JSON.stringify({
            email: this.email,
            password: this.password
          })
        });

        const data = await response.json();

        if (!response.ok) {
          this.errorMessage = data.message || "Login failed";
          return;
        }

        this.$emit("login-success", {
          user: data.user,
          access_token: data.access_token
        });
      } catch (error) {
        this.errorMessage = "Unable to connect to the server.";
      } finally {
        this.loading = false;
      }
    }
  }
};
</script>