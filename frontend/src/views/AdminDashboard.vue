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


            <!-- Examiner Management -->
            <section v-else-if="activeSection === 'examiners'">

                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5>Examiner Management</h5>

                    <button class="btn btn-primary" @click="showAddExaminerModal = true">
                        + Add Examiner
                    </button>
                </div>

                <div class="content-card">

                    <p v-if="loadingExaminers">Loading examiners...</p>

                    <p v-else-if="examinerError" class="text-danger">
                        {{ examinerError }}
                    </p>

                    <div v-else class="table-responsive">

                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Name</th>
                                    <th>Email</th>
                                    <th>Department</th>
                                    <th>Contact</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>
                                <tr v-for="examiner in examiners" :key="examiner.id">

                                    <td>{{ examiner.name }}</td>
                                    <td>{{ examiner.email }}</td>
                                    <td>{{ examiner.department }}</td>
                                    <td>{{ examiner.contact_details || "-" }}</td>

                                    <td>
                                        <span class="badge" :class="examiner.is_active ? 'bg-success' : 'bg-secondary'">
                                            {{ examiner.is_active ? "Active" : "Inactive" }}
                                        </span>
                                    </td>

                                    <td>
                                        <div class="d-flex gap-2">

                                            <button class="btn btn-sm btn-primary" @click="viewExaminer(examiner.id)">
                                                View
                                            </button>

                                            <button class="btn btn-sm btn-primary" @click="deleteExaminer(examiner)">
                                                Delete
                                            </button>

                                        </div>
                                    </td>

                                </tr>

                                <tr v-if="examiners.length === 0">
                                    <td colspan="6" class="text-center">
                                        No examiners found.
                                    </td>
                                </tr>
                            </tbody>

                        </table>

                    </div>
                </div>


                <!-- View Examiner Modal -->
                <div v-if="showViewExaminerModal">

                    <div class="modal-backdrop show"></div>

                    <div class="modal d-block" tabindex="-1">
                        <div class="modal-dialog modal-dialog-centered">
                            <div class="modal-content">

                                <div class="modal-header">
                                    <h5 class="modal-title">Examiner Details</h5>
                                    <button type="button" class="btn-close" @click="showViewExaminerModal = false">
                                    </button>
                                </div>

                                <div class="modal-body">

                                    <p v-if="loadingExaminerDetails">
                                        Loading examiner details...
                                    </p>

                                    <p v-else-if="examinerDetailsError" class="text-danger">
                                        {{ examinerDetailsError }}
                                    </p>

                                    <div v-else-if="selectedExaminer">

                                        <div class="mb-3">
                                            <label class="form-label">Examiner Name</label>
                                            <input class="form-control" :value="selectedExaminer.name" disabled>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Email</label>
                                            <input class="form-control" :value="selectedExaminer.email" disabled>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Department</label>
                                            <input class="form-control" :value="selectedExaminer.department" disabled>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Contact Details</label>
                                            <input class="form-control" :value="selectedExaminer.contact_details || '-'"
                                                disabled>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Account Status</label>
                                            <select class="form-select" v-model="selectedExaminer.is_active">
                                                <option :value="true">Active</option>
                                                <option :value="false">Inactive</option>
                                            </select>
                                        </div>

                                        <p v-if="statusUpdateError" class="text-danger">
                                            {{ statusUpdateError }}
                                        </p>

                                    </div>
                                </div>

                                <div class="modal-footer">

                                    <button class="btn btn-secondary" @click="showViewExaminerModal = false">
                                        Close
                                    </button>

                                    <button class="btn btn-primary" @click="updateExaminerStatus"
                                        :disabled="savingExaminerStatus || loadingExaminerDetails || !selectedExaminer">
                                        {{ savingExaminerStatus ? "Saving..." : "Save Changes" }}
                                    </button>

                                </div>

                            </div>
                        </div>
                    </div>

                </div>



                <!-- Add Examiner Modal -->
                <div v-if="showAddExaminerModal">

                    <div class="modal-backdrop show"></div>

                    <div class="modal d-block" tabindex="-1">
                        <div class="modal-dialog modal-dialog-centered">
                            <div class="modal-content">

                                <div class="modal-header">
                                    <h5 class="modal-title">Add New Examiner</h5>
                                    <button type="button" class="btn-close" @click="closeAddExaminerModal">
                                    </button>
                                </div>

                                <form @submit.prevent="createExaminer">

                                    <div class="modal-body">

                                        <div class="mb-3">
                                            <label class="form-label">Name</label>
                                            <input type="text" class="form-control" v-model.trim="newExaminer.name"
                                                required>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Email</label>
                                            <input type="email" class="form-control" v-model.trim="newExaminer.email"
                                                required>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Password</label>

                                            <div class="input-group">
                                                <input :type="showExaminerPassword ? 'text' : 'password'"
                                                    class="form-control" v-model="newExaminer.password" minlength="8"
                                                    required>

                                                <button type="button" class="btn btn-secondary"
                                                    @click="showExaminerPassword = !showExaminerPassword">
                                                    {{ showExaminerPassword ? "Hide" : "Show" }}
                                                </button>
                                            </div>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Department</label>
                                            <input type="text" class="form-control"
                                                v-model.trim="newExaminer.department" required>
                                        </div>

                                        <div class="mb-3">
                                            <label class="form-label">Contact Details</label>
                                            <input type="text" class="form-control"
                                                v-model.trim="newExaminer.contact_details">
                                        </div>

                                        <p v-if="addExaminerError" class="text-danger">
                                            {{ addExaminerError }}
                                        </p>

                                    </div>

                                    <div class="modal-footer">

                                        <button type="button" class="btn btn-secondary" @click="closeAddExaminerModal">
                                            Cancel
                                        </button>

                                        <button type="submit" class="btn btn-primary" :disabled="savingExaminer">
                                            {{ savingExaminer ? "Saving..." : "Save Examiner" }}
                                        </button>

                                    </div>

                                </form>

                            </div>
                        </div>
                    </div>

                </div>




            </section>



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
        },
        token: {
            type: String,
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

                { id: "slots", label: "Slots & Bookings" },
                { id: "results", label: "Results" },
                { id: "annoncement", label: "Annoncement" },
                { id: "reports", label: "Reports" }
            ],
            // Examiner list
            examiners: [],
            loadingExaminers: false,
            examinerError: "",


            // Add Examiner
            showAddExaminerModal: false,
            savingExaminer: false,
            addExaminerError: "",
            showExaminerPassword: false,

            // View Examiner
            showViewExaminerModal: false,
            loadingExaminerDetails: false,
            examinerDetailsError: "",
            selectedExaminer: null,

            // Update Examiner Status
            savingExaminerStatus: false,
            statusUpdateError: "",

            editExaminerData: {
                id: null,
                name: "",
                email: "",
                is_active: true
            },
            newExaminer: {
                name: "",
                email: "",
                password: "",
                contact_details: "",
                department: ""
            }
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
            if (newSection === "examiners") {
                this.fetchExaminers();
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
                        method: "GET",
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to fetch courses");
                }

                this.courses = data.courses;

            } catch (error) {
                console.error("Fetch courses error:", error);
                this.courseError = error.message;

            } finally {
                this.loadingCourses = false;
            }
        },

        authHeaders() {
            return {
                Authorization: `Bearer ${this.token}`
            };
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
                        headers: {
                            ...this.authHeaders(),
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
                        headers: {
                            ...this.authHeaders(),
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
                        headers: this.authHeaders()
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
        },
        async fetchExaminers() {
            this.loadingExaminers = true;
            this.examinerError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/examiners",
                    {
                        method: "GET",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to fetch examiners");
                }

                this.examiners = data.examiners;

            } catch (error) {
                console.error("Fetch examiners error:", error);
                this.examinerError = error.message;

            } finally {
                this.loadingExaminers = false;
            }
        },
        closeAddExaminerModal() {
            this.showAddExaminerModal = false;
            this.addExaminerError = "";
            this.showExaminerPassword = false;
            this.newExaminer = {
                name: "",
                email: "",
                password: "",
                contact_details: "",
                department: ""
            };
        },

        async createExaminer() {
            this.savingExaminer = true;
            this.addExaminerError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/examiners",
                    {
                        method: "POST",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(this.newExaminer)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to create examiner");
                }

                this.closeAddExaminerModal();
                await this.fetchExaminers();

            } catch (error) {
                this.addExaminerError = error.message;

            } finally {
                this.savingExaminer = false;
            }
        },
        // async viewExaminer(examinerId) {
        //     this.showViewExaminerModal = true;
        //     this.loadingExaminerDetails = true;
        //     this.examinerDetailsError = "";
        //     this.selectedExaminer = null;

        //     try {
        //         const response = await fetch(
        //             `http://localhost:5000/api/admin/examiners/${examinerId}`,
        //             {
        //                 method: "GET",
        //                 headers: this.authHeaders()
        //             }
        //         );

        //         const data = await response.json();

        //         if (!response.ok) {
        //             throw new Error(data.message || "Failed to load examiner");
        //         }

        //         this.selectedExaminer = data.examiner;

        //     } catch (error) {
        //         this.examinerDetailsError = error.message;

        //     } finally {
        //         this.loadingExaminerDetails = false;
        //     }
        // },
        async viewExaminer(examinerId) {
            this.showViewExaminerModal = true;
            this.loadingExaminerDetails = true;
            this.examinerDetailsError = "";
            this.statusUpdateError = "";
            this.selectedExaminer = null;

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examiners/${examinerId}`,
                    {
                        method: "GET",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load examiner");
                }

                this.selectedExaminer = data.examiner;

            } catch (error) {
                this.examinerDetailsError = error.message;

            } finally {
                this.loadingExaminerDetails = false;
            }
        },

        async updateExaminerStatus() {
            this.savingExaminerStatus = true;
            this.statusUpdateError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examiners/${this.selectedExaminer.id}/status`,
                    {
                        method: "PUT",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            is_active: this.selectedExaminer.is_active
                        })
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to update status");
                }

                await this.fetchExaminers();

                this.showViewExaminerModal = false;

            } catch (error) {
                this.statusUpdateError = error.message;

            } finally {
                this.savingExaminerStatus = false;
            }
        },
        async deleteExaminer(examiner) {
            const confirmed = confirm(
                `Are you sure you want to delete ${examiner.name}?`
            );

            if (!confirmed) return;

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examiners/${examiner.id}`,
                    {
                        method: "DELETE",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to delete examiner");
                }

                await this.fetchExaminers();

            } catch (error) {
                alert(error.message);
            }
        },

    }

};
</script>