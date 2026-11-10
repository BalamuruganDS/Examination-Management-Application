<template>
    <div class="admin-layout">

        <!-- Sidebar -->
        <aside class="sidebar">

            <div class="sidebar-brand">
                <h4>EMP</h4>
                <small>Examination Portal</small>
            </div>

            <div class="sidebar-menu">
                <p class="menu-heading">MAIN MENU</p>

                <button v-for="item in menuItems" :key="item.id" class="menu-item"
                    :class="{ active: activeSection === item.id }" @click="activeSection = item.id">
                    {{ item.label }}
                </button>
            </div>

            <div class="sidebar-footer">
                <button class="logout-btn" @click="$emit('logout')">
                    Logout
                </button>
            </div>

        </aside>

        <!-- Main Content -->
        <main class="main-content">

            <!-- Header -->
            <header class="dashboard-header">
                <div>
                    <h3>{{ currentTitle }}</h3>
                    <p>Welcome, {{ user.name }}</p>
                </div>

                <div class="admin-info">
                    <span>{{ user.name }}</span>
                    <small>Administrator</small>
                </div>
            </header>

            <!-- Dashboard Overview -->
            <section v-if="activeSection === 'dashboard'">

                <h5 class="section-title">Overview</h5>

                <div class="row g-3">

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Courses</p>
                            <h3>0</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Examiners</p>
                            <h3>0</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Examinations</p>
                            <h3>0</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Students</p>
                            <h3>0</h3>
                        </div>
                    </div>

                </div>

            </section>

            <!-- Course Management -->

            <section v-else-if="activeSection === 'courses'">
                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5>Course Management</h5>

                    <button class="btn btn-primary" @click="showAddCourseModal = true">
                        + Add Course
                    </button>
                </div>

                <div class="content-card">

                    <p v-if="loadingCourses">Loading courses...</p>

                    <p v-else-if="courseError" class="text-danger">
                        {{ courseError }}
                    </p>

                    <div v-else class="table-responsive">


                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Course Code</th>
                                    <th>Course Name</th>
                                    <th>Description</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>
                                <tr v-for="course in courses" :key="course.id">

                                    <td>{{ course.course_code }}</td>
                                    <td>{{ course.course_name }}</td>
                                    <td>{{ course.description || "-" }}</td>

                                    <td>
                                        <span class="badge"
                                            :class="course.status === 'Active' ? 'bg-success' : 'bg-secondary'">
                                            {{ course.status }}
                                        </span>
                                    </td>

                                    <td>
                                        <button class="btn btn-sm btn-primary me-2" @click="openEditCourse(course)">
                                            Edit
                                        </button>

                                        <button class="btn btn-sm btn-danger" @click="deleteCourse(course)">
                                            Delete
                                        </button>
                                    </td>

                                </tr>

                                <tr v-if="courses.length === 0">
                                    <td colspan="5" class="text-center">
                                        No courses found.
                                    </td>
                                </tr>
                            </tbody>

                        </table>

                    </div>

                </div>

                <!-- Add Course Modal -->
                <div v-if="showAddCourseModal">

                    <div class="modal-backdrop show"></div>

                    <div class="modal d-block" tabindex="-1">
                        <div class="modal-dialog modal-dialog-centered">
                            <div class="modal-content">

                                <div class="modal-header">
                                    <h5 class="modal-title">Add New Course</h5>

                                    <button type="button" class="btn-close" @click="closeAddCourseModal"></button>
                                </div>

                                <form @submit.prevent="createCourse">

                                    <div class="modal-body">

                                        <div class="mb-3">
                                            <label class="form-label">Course Code</label>
                                            <input type="text" class="form-control" v-model.trim="newCourse.course_code"
                                                maxlength="20" required placeholder="Example: CS103">
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Course Name</label>
                                            <input type="text" class="form-control" v-model.trim="newCourse.course_name"
                                                maxlength="150" required placeholder="Enter course name">
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Description</label>
                                            <textarea class="form-control" v-model.trim="newCourse.description" rows="3"
                                                placeholder="Enter course description"></textarea>
                                        </div>

                                        <p v-if="addCourseError" class="text-danger">
                                            {{ addCourseError }}
                                        </p>

                                    </div>

                                    <div class="modal-footer">

                                        <button type="button" class="btn btn-secondary" @click="closeAddCourseModal">
                                            Cancel
                                        </button>

                                        <button type="submit" class="btn btn-primary" :disabled="savingCourse">
                                            {{ savingCourse ? "Saving..." : "Save Course" }}
                                        </button>

                                    </div>

                                </form>

                            </div>
                        </div>
                    </div>

                </div>

                <!-- Edit Course Modal -->
                <div v-if="showEditCourseModal">

                    <div class="modal-backdrop show"></div>

                    <div class="modal d-block" tabindex="-1">
                        <div class="modal-dialog modal-dialog-centered">
                            <div class="modal-content">

                                <div class="modal-header">
                                    <h5 class="modal-title">Edit Course</h5>

                                    <button type="button" class="btn-close" @click="closeEditCourseModal"></button>
                                </div>

                                <form @submit.prevent="updateCourse">

                                    <div class="modal-body">

                                        <div class="mb-3">
                                            <label class="form-label">Course Code</label>
                                            <input type="text" class="form-control"
                                                v-model.trim="editCourseData.course_code" maxlength="20" required>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Course Name</label>
                                            <input type="text" class="form-control"
                                                v-model.trim="editCourseData.course_name" maxlength="150" required>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Description</label>
                                            <textarea class="form-control" v-model.trim="editCourseData.description"
                                                rows="3"></textarea>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Status</label>
                                            <select class="form-select" v-model="editCourseData.status">
                                                <option value="Active">Active</option>
                                                <option value="Inactive">Inactive</option>
                                            </select>
                                        </div>

                                        <p v-if="editCourseError" class="text-danger">
                                            {{ editCourseError }}
                                        </p>

                                    </div>

                                    <div class="modal-footer">

                                        <button type="button" class="btn btn-secondary" @click="closeEditCourseModal">
                                            Cancel
                                        </button>

                                        <button type="submit" class="btn btn-primary" :disabled="updatingCourse">
                                            {{ updatingCourse ? "Updating..." : "Update Course" }}
                                        </button>

                                    </div>

                                </form>

                            </div>
                        </div>
                    </div>

                </div>


            </section>


            <!-- Other Sections -->
            <section v-else class="content-card">
                <h5>{{ currentTitle }}</h5>
                <p>This section will be developed next.</p>
            </section>

        </main>

    </div>
</template>

<script>

export default {
    name: "AdminDashboard",

    props: {
        user: {
            type: Object,
            required: true
        }
    },

    emits: ["logout"],


    data() {
        return {
            activeSection: "dashboard",

            // Course list
            courses: [],
            loadingCourses: false,
            courseError: "",

            // Add Course
            showAddCourseModal: false,
            savingCourse: false,
            addCourseError: "",

            newCourse: {
                course_code: "",
                course_name: "",
                description: ""
            },

            // Edit Course
            showEditCourseModal: false,
            updatingCourse: false,
            editCourseError: "",

            editCourseData: {
                id: null,
                course_code: "",
                course_name: "",
                description: "",
                status: "Active"
            },

            // Sidebar menu
            menuItems: [
                { id: "dashboard", label: "Dashboard" },
                { id: "courses", label: "Courses" },
                { id: "examiners", label: "Examiners" },
                { id: "examinations", label: "Examinations" },
                { id: "rubrics", label: "Rubrics" },
                { id: "slots", label: "Slots & Bookings" },
                { id: "results", label: "Results" },
                { id: "reports", label: "Reports" }
            ]
        };
    },


    computed: {
        currentTitle() {
            const item = this.menuItems.find(
                item => item.id === this.activeSection
            );

            return item ? item.label : "Dashboard";
        }
    },
    watch: {
        activeSection(newSection) {
            if (newSection === "courses") {
                this.fetchCourses();
            }
        }
    },

    methods: {
        async fetchCourses() {

            this.loadingCourses = true;
            this.courseError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/courses",
                    {
                        credentials: "include"
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to fetch courses");
                }

                this.courses = data.courses;

            } catch (error) {
                this.courseError = error.message;
            } finally {
                this.loadingCourses = false;
            }


        },

        closeAddCourseModal() {

            this.showAddCourseModal = false;
            this.addCourseError = "";

            this.newCourse = {
                course_code: "",
                course_name: "",
                description: ""
            };
        },

        async createCourse() {

            this.savingCourse = true;
            this.addCourseError = "";

            try {

                const response = await fetch(
                    "http://localhost:5000/api/admin/courses",
                    {
                        method: "POST",
                        credentials: "include",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(this.newCourse)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to create course");
                }

                this.closeAddCourseModal();
                await this.fetchCourses();

            } catch (error) {

                this.addCourseError = error.message;

            } finally {

                this.savingCourse = false;

            }
        },

        openEditCourse(course) {

            this.editCourseData = {
                id: course.id,
                course_code: course.course_code,
                course_name: course.course_name,
                description: course.description || "",
                status: course.status
            };

            this.editCourseError = "";
            this.showEditCourseModal = true;
        },

        closeEditCourseModal() {

            this.showEditCourseModal = false;
            this.editCourseError = "";

        },

        async updateCourse() {

            this.updatingCourse = true;
            this.editCourseError = "";

            try {

                const response = await fetch(
                    `http://localhost:5000/api/admin/courses/${this.editCourseData.id}`,
                    {
                        method: "PUT",
                        credentials: "include",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(this.editCourseData)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to update course");
                }

                this.closeEditCourseModal();
                await this.fetchCourses();

            } catch (error) {

                this.editCourseError = error.message;

            } finally {

                this.updatingCourse = false;

            }
        },

        async deleteCourse(course) {

            const confirmed = window.confirm(
                `Are you sure you want to delete ${course.course_name}?`
            );

            if (!confirmed) {
                return;
            }

            try {

                const response = await fetch(
                    `http://localhost:5000/api/admin/courses/${course.id}`,
                    {
                        method: "DELETE",
                        credentials: "include"
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to delete course");
                }

                await this.fetchCourses();

                alert("Course deleted successfully.");

            } catch (error) {

                alert(error.message);

            }
        }

    }

};
</script>