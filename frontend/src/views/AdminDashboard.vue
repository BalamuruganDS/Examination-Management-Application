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
                    :class="{ active: activeSection === item.id }" @click="
                        if (activeSection === 'examinations' && item.id === 'examinations') {
                            loadExaminationTab();
                        }
                        activeSection = item.id;
                    if (item.id === 'reports') {
                        fetchMonthlyReport();
                    }
                    ">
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


            <Announcements v-if="activeSection === 'announcements'" :token="token" is-admin />

            <!-- Dashboard Overview -->
            <section v-if="activeSection === 'dashboard'">

                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5 class="section-title mb-0">Overview</h5>

                    <button class="btn btn-outline-primary btn-sm" @click="refreshDashboard"
                        :disabled="loadingDashboardStats">
                        {{ loadingDashboardStats ? "Refreshing..." : "Refresh" }}
                    </button>
                </div>

                <div v-if="loadingDashboardStats" class="text-muted py-3">
                    Loading dashboard statistics...
                </div>

                <div v-else-if="dashboardStatsError" class="alert alert-danger">
                    {{ dashboardStatsError }}
                </div>

                <div v-else class="row g-3">

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Courses</p>
                            <h3>{{ dashboardStats.total_courses }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Students</p>
                            <h3>{{ dashboardStats.total_students }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Examiners</p>
                            <h3>{{ dashboardStats.total_examiners }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Examinations</p>
                            <h3>{{ dashboardStats.total_examinations }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Total Bookings</p>
                            <h3>{{ dashboardStats.total_bookings }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Completed Examinations</p>
                            <h3>{{ dashboardStats.completed_examinations }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Pending Evaluations</p>
                            <h3>{{ dashboardStats.pending_evaluations }}</h3>
                        </div>
                    </div>

                    <div class="col-md-6 col-xl-3">
                        <div class="stat-card">
                            <p>Published Results</p>
                            <h3>{{ dashboardStats.published_results }}</h3>
                        </div>
                    </div>

                </div>

                <!-- Upcoming Examinations -->
                <div class="mt-4">
                    <h5 class="section-title">Upcoming Examinations</h5>

                    <div v-if="loadingDashboardOverview" class="text-muted py-2">
                        Loading examination details...
                    </div>

                    <div v-else-if="dashboardOverviewError" class="text-danger">
                        {{ dashboardOverviewError }}
                    </div>

                    <div v-else class="content-card">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Course</th>
                                        <th>Date</th>
                                        <th>Time From</th>
                                        <th>Time To</th>
                                        <th>Bookings</th>
                                        <th>Capacity</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="exam in dashboardOverview.upcoming_examinations" :key="exam.id">
                                        <td>{{ exam.examination_name }}</td>
                                        <td>{{ exam.course_name }}</td>
                                        <td>{{ formatDate(exam.date) }}</td>
                                        <td>{{ formatTime(exam.time_from) || "-" }}</td>
                                        <td>{{ formatTime(exam.time_to) || "-" }}</td>
                                        <td>{{ exam.bookings }}</td>
                                        <td>{{ exam.capacity }}</td>
                                    </tr>

                                    <tr v-if="dashboardOverview.upcoming_examinations.length === 0">
                                        <td colspan="7" class="text-center">
                                            No upcoming examinations.
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Current Booking Period -->
                <div class="mt-4">
                    <h5 class="section-title">Examinations in Booking Period</h5>

                    <div class="content-card">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Course</th>
                                        <th>Date</th>
                                        <th>Time From</th>
                                        <th>Time To</th>
                                        <th>Bookings</th>
                                        <th>Capacity</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="exam in dashboardOverview.booking_period_examinations" :key="exam.id">
                                        <td>{{ exam.examination_name }}</td>
                                        <td>{{ exam.course_name }}</td>
                                        <td>{{ formatDate(exam.date) }}</td>
                                        <td>{{ formatTime(exam.time_from) || "-" }}</td>
                                        <td>{{ formatTime(exam.time_to) || "-" }}</td>
                                        <td>{{ exam.bookings }}</td>
                                        <td>{{ exam.capacity }}</td>
                                    </tr>

                                    <tr v-if="dashboardOverview.booking_period_examinations.length === 0">
                                        <td colspan="7" class="text-center">
                                            No examinations are currently accepting bookings.
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>
                    </div>
                </div>

                <!-- Pending Evaluations -->
                <div class="mt-4">
                    <h5 class="section-title">Pending Evaluations</h5>

                    <div class="content-card">
                        <div class="table-responsive">
                            <table class="table table-hover">
                                <thead>
                                    <tr>
                                        <th>Examination</th>
                                        <th>Course</th>
                                        <th>Total Attended</th>
                                        <th>Evaluated</th>
                                        <th>Pending</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="exam in dashboardOverview.pending_evaluations" :key="exam.id">
                                        <td>{{ exam.examination_name }}</td>
                                        <td>{{ exam.course_name }}</td>
                                        <td>{{ exam.total_attended }}</td>
                                        <td>{{ exam.evaluated }}</td>
                                        <td>{{ exam.pending }}</td>
                                    </tr>

                                    <tr v-if="dashboardOverview.pending_evaluations.length === 0">
                                        <td colspan="5" class="text-center">
                                            No pending evaluations.
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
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
                <div class="slots-search-panel">
                    <div class="row g-3">
                        <div class="col-md-7">
                            <input type="text" class="form-control" v-model="courseSearch"
                                placeholder="Search by course code, name or description..." />
                        </div>
                    </div>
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
                                <tr v-for="course in filteredCourses" :key="course.id">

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

                                <tr v-if="filteredCourses.length === 0">
                                    <td colspan="5" class="text-center">
                                        No matching courses found.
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

            <!-- Examiner Management -->
            <section v-else-if="activeSection === 'examiners'">

                <div class="d-flex justify-content-between align-items-center mb-3">
                    <h5>Examiner Management</h5>

                    <button class="btn btn-primary" @click="showAddExaminerModal = true">
                        + Add Examiner
                    </button>
                </div>
                <div class="slots-search-panel">
                    <div class="row g-3">
                        <div class="col-md-7">
                            <input type="text" class="form-control" v-model="examinerSearch"
                                placeholder="Search by examiner name, email or department..." />
                        </div>
                    </div>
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
                                <tr v-for="examiner in filteredExaminers" :key="examiner.id">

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

                                            <button class="btn btn-sm btn-danger" @click="deleteExaminer(examiner)">
                                                Delete
                                            </button>

                                        </div>
                                    </td>

                                </tr>

                                <tr v-if="filteredExaminers.length === 0">
                                    <td colspan="6" class="text-center">
                                        No matching examiners found.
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


            <section v-else-if="activeSection === 'examinations'">

                <!-- EXAMINATIONS -->


                <!-- Tabs -->
                <div class="d-flex gap-2 mb-4">
                    <button class="btn" :class="examinationTab === 'create' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="examinationTab = 'create'; loadExaminationTab()">
                        Create Examination
                    </button>

                    <button class="btn" :class="examinationTab === 'list' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="examinationTab = 'list'; loadExaminationTab()">
                        Examination List
                    </button>
                </div>

                <!-- CREATE EXAMINATION -->
                <div v-if="examinationTab === 'create'">

                    <h4 class="mb-3">Create Examination</h4>

                    <p v-if="loadingCourses || loadingExaminers" role="status">Loading courses and examiners…</p>
                    <div v-else-if="courseError || examinerError" class="alert alert-danger" role="alert">
                        Could not load the courses or examiners.
                        <button type="button" class="btn btn-sm btn-outline-danger ms-2" @click="loadExaminationTab">
                            Retry
                        </button>
                    </div>

                    <form @submit.prevent="createExamination">

                        <!-- Examination Information -->
                        <div class="p-3 rounded mb-4" style="background: #EFE9E1;">
                            <h5>Examination Information</h5>

                            <div class="row g-3 mt-1">

                                <div class="col-md-6">
                                    <label class="form-label">Course</label>
                                    <select v-model="newExamination.course_id" class="form-select" required>
                                        <option value="">Select Course</option>
                                        <option v-for="course in courses" :key="course.id" :value="course.id">
                                            {{ course.course_name }}
                                        </option>
                                    </select>
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">Examination Name</label>
                                    <input v-model="newExamination.examination_name" class="form-control" required />
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Examination Type</label>
                                    <select v-model="newExamination.examination_type" class="form-select" required>
                                        <option value="Viva">Viva</option>
                                        <option value="Practical">Practical</option>
                                        <option value="Project Demo">Project Demo</option>
                                        <option value="Assessment">Assessment</option>
                                    </select>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Duration (Minutes)</label>
                                    <input type="number" v-model.number="newExamination.duration" class="form-control"
                                        min="1" required />
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Maximum Marks</label>
                                    <input type="number" v-model.number="newExamination.maximum_marks"
                                        class="form-control" min="1" required />
                                </div>
                                <div class="col-md-4">
                                    <label class="form-label">Examination Date</label>
                                    <input type="date" v-model="newExamination.examination_date" class="form-control"
                                        required />
                                </div>

                            </div>
                        </div>

                        <!-- Slot Creation Timeline -->
                        <div class="p-3 rounded mb-4" style="background: #EFE9E1;">
                            <h5>Slot Creation Timeline</h5>

                            <div class="row g-3 mt-1">
                                <div class="col-md-6">
                                    <label class="form-label">Start Date & Time</label>
                                    <input type="datetime-local" v-model="newExamination.slot_creation_start"
                                        class="form-control" required />
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">End Date & Time</label>
                                    <input type="datetime-local" v-model="newExamination.slot_creation_end"
                                        class="form-control" required />
                                </div>
                            </div>
                        </div>

                        <!-- Slot Booking Timeline -->
                        <div class="p-3 rounded mb-4" style="background: #EFE9E1;">
                            <h5>Slot Booking Timeline</h5>

                            <div class="row g-3 mt-1">
                                <div class="col-md-6">
                                    <label class="form-label">Start Date & Time</label>
                                    <input type="datetime-local" v-model="newExamination.slot_booking_start"
                                        class="form-control" required />
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">End Date & Time</label>
                                    <input type="datetime-local" v-model="newExamination.slot_booking_end"
                                        class="form-control" required />
                                </div>
                            </div>
                        </div>

                        <div v-if="addExaminationError" class="alert alert-danger">
                            {{ addExaminationError }}
                        </div>

                        <button type="submit" class="btn btn-primary" :disabled="savingExamination">
                            {{ savingExamination ? 'Creating...' : 'Create Examination' }}
                        </button>

                    </form>
                </div>

                <!-- EXAMINATION LIST -->
                <div v-if="examinationTab === 'list'">

                    <div class="d-flex justify-content-between align-items-center mb-3">
                        <h4>Examination Management</h4>

                        <button class="btn btn-primary" @click="examinationTab = 'create'; loadExaminationTab()">
                            Add Examination
                        </button>
                    </div>

                    <div v-if="loadingExaminations" class="text-center p-4">
                        Loading examinations...
                    </div>

                    <div v-else-if="examinationError" class="alert alert-danger" role="alert">
                        {{ examinationError }}
                        <button type="button" class="btn btn-sm btn-outline-danger ms-2" @click="fetchExaminations">
                            Retry
                        </button>
                    </div>

                    <div v-else>


                        <!-- DRAFT EXAMINATIONS -->
                        <div class="mb-5">
                            <h5 class="mb-3">Draft Examinations</h5>

                            <div v-if="draftExaminations.length === 0" class="text-center p-4 border rounded">
                                No draft examinations found.
                            </div>

                            <div v-else class="table-responsive">
                                <table class="table table-hover align-middle">

                                    <thead>
                                        <tr>
                                            <th>Course</th>
                                            <th>Examination</th>
                                            <th>Type</th>
                                            <th>Examination Date</th>
                                            <th>Duration</th>
                                            <th>Maximum Marks</th>
                                            <th>Examiners</th>
                                            <th>Status</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>

                                    <tbody>
                                        <tr v-for="exam in draftExaminations" :key="exam.id">
                                            <td>{{ exam.course_name }}</td>
                                            <td>{{ exam.examination_name }}</td>
                                            <td>{{ exam.examination_type }}</td>
                                            <td>{{ exam.examination_date || 'Not set' }}</td>
                                            <td>{{ exam.duration }} min</td>
                                            <td>{{ exam.maximum_marks }}</td>

                                            <td>
                                                <span v-if="exam.examiners && exam.examiners.length">
                                                    {{exam.examiners.map(e => e.name).join(', ')}}
                                                </span>
                                                <span v-else>Not assigned</span>
                                            </td>

                                            <td>
                                                <span :class="['status-badge', statusClass(exam.examination_status)]">
                                                    {{ exam.examination_status }}
                                                </span>

                                            </td>

                                            <td>
                                                <div class="d-flex flex-wrap gap-1">
                                                    <button class="btn btn-sm btn-luxe-edit"
                                                        @click="openEditExamination(exam)">
                                                        Edit
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-assign"
                                                        @click="openAssignExaminer(exam)">
                                                        Assign Examiner
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-rubric"
                                                        @click="openManageRubrics(exam)">
                                                        Rubrics
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-delete"
                                                        @click="deleteExamination(exam)">
                                                        Delete
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>

                                </table>
                            </div>
                        </div>

                        <!-- Examination Search and Phase Filter -->
                        <div class="slots-search-panel">
                            <div class="row g-3 align-items-center">

                                <!-- Search -->
                                <div class="col-md-7">
                                    <input type="text" class="form-control" v-model="examinationSearch"
                                        placeholder="Search by course or examination name..." />
                                </div>

                                <!-- Phase Filter -->
                                <div class="col-md-5">
                                    <select class="form-select" v-model="selectedExaminationPhase">
                                        <option value="All">All Phases</option>

                                        <option value="Pre-Slot Creation">
                                            Pre-Slot Creation
                                        </option>
                                        <option value="Slot Creation">Slot Creation</option>
                                        <option value="Between Phases">Between Phases</option>
                                        <option value="Booking Period">Booking Period</option>

                                    </select>
                                </div>

                            </div>
                        </div>


                        <!-- OTHER EXAMINATIONS -->
                        <div>
                            <h5 class="mb-3">Pushed Examinations</h5>

                            <div v-if="onGoingexaminations.length === 0" class="text-center p-4 border rounded">
                                No pushed examinations found.
                            </div>

                            <div v-else class="table-responsive">
                                <table class="table table-hover align-middle">

                                    <thead>
                                        <tr>
                                            <th>Course</th>
                                            <th>Examination</th>
                                            <th>Type</th>
                                            <th>Examination Date</th>
                                            <th>Duration</th>
                                            <th>Maximum Marks</th>
                                            <th>Examiners</th>
                                            <th>Status</th>
                                            <th>Actions</th>
                                        </tr>
                                    </thead>

                                    <tbody>
                                        <tr v-for="exam in onGoingexaminations" :key="exam.id">
                                            <td>{{ exam.course_name }}</td>
                                            <td>{{ exam.examination_name }}</td>
                                            <td>{{ exam.examination_type }}</td>
                                            <td>{{ exam.examination_date || 'Not set' }}</td>
                                            <td>{{ exam.duration }} min</td>
                                            <td>{{ exam.maximum_marks }}</td>

                                            <td>
                                                <span v-if="exam.examiners && exam.examiners.length">
                                                    {{exam.examiners.map(e => e.name).join(', ')}}
                                                </span>
                                                <span v-else>Not assigned</span>
                                            </td>

                                            <td>
                                                <span :class="['status-badge', statusClass(exam.phase)]">
                                                    {{ exam.phase }}
                                                </span>
                                            </td>

                                            <td>
                                                <div class="d-flex flex-wrap gap-1">
                                                    <button class="btn btn-sm btn-luxe-edit"
                                                        @click="openEditExamination(exam)">
                                                        Edit
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-assign"
                                                        @click="openAssignExaminer(exam)">
                                                        Assign Examiner
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-rubric"
                                                        @click="openManageRubrics(exam)">
                                                        Rubrics
                                                    </button>

                                                    <button class="btn btn-sm btn-luxe-delete"
                                                        @click="deleteExamination(exam)">
                                                        Delete
                                                    </button>
                                                </div>
                                            </td>
                                        </tr>
                                    </tbody>

                                </table>
                            </div>
                        </div>

                    </div>
                </div>

                <!-- EDIT EXAMINATION POPUP -->
                <div v-if="showEditExaminationModal" class="examination-modal-overlay"
                    @click.self="closeEditExaminationModal">

                    <div class="examination-modal">

                        <div class="d-flex justify-content-between align-items-center mb-4">
                            <h5 class="mb-0">Edit Examination</h5>

                            <button type="button" class="btn-close" @click="closeEditExaminationModal">
                            </button>
                        </div>

                        <form @submit.prevent="updateExamination">

                            <div class="row g-3">

                                <div class="col-md-6">
                                    <label class="form-label">Course</label>
                                    <select v-model="editExaminationData.course_id" class="form-select" required>
                                        <option v-for="course in courses" :key="course.id" :value="course.id">
                                            {{ course.course_name }}
                                        </option>
                                    </select>
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">Examination Name</label>
                                    <input v-model="editExaminationData.examination_name" class="form-control" required>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Type</label>
                                    <select v-model="editExaminationData.examination_type" class="form-select">
                                        <option>Viva</option>
                                        <option>Practical</option>
                                        <option>Project Demo</option>
                                        <option>Assessment</option>
                                    </select>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Duration</label>
                                    <input type="number" min="1" v-model.number="editExaminationData.duration"
                                        class="form-control" required>
                                </div>

                                <div class="col-md-4">
                                    <label class="form-label">Maximum Marks</label>
                                    <input type="number" min="1" v-model.number="editExaminationData.maximum_marks"
                                        class="form-control" required>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label">Examination Date</label>
                                    <input type="date" v-model="editExaminationData.examination_date"
                                        class="form-control" required>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label">Examination Status</label>

                                    <select v-model="editExaminationData.examination_status"
                                        :class="['form-select', statusClass(editExaminationData.examination_status)]"
                                        required>
                                        <option value="Draft">Draft</option>
                                        <option value="Slot Creation">Slot Creation</option>
                                        <option value="Booking Open">Booking Open</option>
                                        <option value="Closed">Closed</option>
                                        <option value="Completed">Completed</option>
                                    </select>
                                </div>
                                <div class="col-md-6">
                                    <label class="form-label">Slot Creation Start</label>
                                    <input type="datetime-local" v-model="editExaminationData.slot_creation_start"
                                        class="form-control" required>
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">Slot Creation End</label>
                                    <input type="datetime-local" v-model="editExaminationData.slot_creation_end"
                                        class="form-control" required>
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">Booking Start</label>
                                    <input type="datetime-local" v-model="editExaminationData.slot_booking_start"
                                        class="form-control" required>
                                </div>

                                <div class="col-md-6">
                                    <label class="form-label">Booking End</label>
                                    <input type="datetime-local" v-model="editExaminationData.slot_booking_end"
                                        class="form-control" required>
                                </div>

                            </div>

                            <div v-if="editExaminationError" class="alert alert-danger mt-3">
                                {{ editExaminationError }}
                            </div>

                            <div class="d-flex justify-content-end gap-2 mt-4">
                                <button type="button" class="btn btn-luxe-muted" @click="closeEditExaminationModal">
                                    Cancel
                                </button>

                                <button type="submit" class="btn btn-luxe-edit" :disabled="updatingExamination">
                                    {{ updatingExamination ? 'Updating...' : 'Save Changes' }}
                                </button>
                            </div>

                        </form>
                    </div>
                </div>
                <!-- ASSIGN EXAMINER POPUP -->
                <div v-if="showAssignExaminerModal" class="examination-modal-overlay"
                    @click.self="showAssignExaminerModal = false">
                    <div class="examination-modal">

                        <div class="d-flex justify-content-between mb-4">
                            <h5>Assign Examiners</h5>

                            <button type="button" class="btn-close" @click="showAssignExaminerModal = false"></button>
                        </div>

                        <p>
                            Examination:
                            <strong>{{ selectedExamination?.examination_name }}</strong>
                        </p>

                        <div v-if="examiners.length === 0" class="alert alert-warning">
                            No examiners available.
                        </div>

                        <div v-for="examiner in examiners" :key="examiner.id" class="form-check mb-3">
                            <input class="form-check-input" type="checkbox" :id="'assign-' + examiner.id"
                                :value="examiner.id" v-model="selectedExaminerIds">

                            <label class="form-check-label" :for="'assign-' + examiner.id">
                                {{ examiner.name }} ({{ examiner.email }})
                            </label>
                        </div>

                        <div v-if="assignExaminerError" class="alert alert-danger">
                            {{ assignExaminerError }}
                        </div>

                        <div class="d-flex justify-content-end gap-2 mt-4">
                            <button class="btn btn-luxe-muted" @click="showAssignExaminerModal = false">
                                Cancel
                            </button>

                            <button class="btn btn-luxe-assign" @click="saveExaminerAssignment"
                                :disabled="savingExaminerAssignment">
                                {{ savingExaminerAssignment ? 'Saving...' : 'Save Assignment' }}
                            </button>
                        </div>

                    </div>
                </div>
                <!-- MANAGE RUBRICS POPUP -->
                <div v-if="showRubricsModal" class="examination-modal-overlay" @click.self="showRubricsModal = false">
                    <div class="examination-modal">

                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <h5>Manage Rubrics</h5>

                            <button type="button" class="btn-close" @click="showRubricsModal = false"></button>
                        </div>

                        <p>
                            Examination:
                            <strong>{{ rubricExamination?.examination_name }}</strong>
                        </p>

                        <p>
                            Maximum Marks:
                            <strong>{{ rubricExamination?.maximum_marks }}</strong>
                        </p>

                        <div v-for="(rubric, index) in rubricItems" :key="index" class="border rounded p-3 mb-3">
                            <div class="d-flex justify-content-between mb-2">
                                <strong>Criterion {{ index + 1 }}</strong>

                                <button type="button" class="btn btn-sm btn-danger" @click="removeRubric(index)">
                                    Remove
                                </button>
                            </div>

                            <div class="row g-2">

                                <div class="col-md-6">
                                    <label class="form-label">Criterion Name</label>
                                    <input v-model="rubric.criterion_name" type="text" class="form-control"
                                        placeholder="Enter criterion name">
                                </div>

                                <div class="col-md-3">
                                    <label class="form-label">Maximum Marks</label>
                                    <input v-model.number="rubric.maximum_marks" type="number" min="0"
                                        class="form-control">
                                </div>

                                <div class="col-md-3">
                                    <label class="form-label">Weightage (%)</label>
                                    <input v-model.number="rubric.weightage" type="number" min="0" max="100"
                                        class="form-control">
                                </div>

                                <div class="col-12">
                                    <label class="form-label">Description</label>
                                    <textarea v-model="rubric.description" class="form-control" rows="2"
                                        placeholder="Describe this criterion"></textarea>
                                </div>

                            </div>
                        </div>

                        <button type="button" class="btn btn-luxe-assign mb-3" @click="addRubric">
                            + Add Criterion
                        </button>

                        <div v-if="rubricError" class="alert alert-danger">
                            {{ rubricError }}
                        </div>

                        <div class="d-flex justify-content-end gap-2">
                            <button type="button" class="btn btn-luxe-muted" @click="showRubricsModal = false">
                                Cancel
                            </button>

                            <button type="button" class="btn btn-luxe-rubric" @click="saveRubrics"
                                :disabled="savingRubrics">
                                {{ savingRubrics ? "Saving..." : "Save Rubrics" }}
                            </button>
                        </div>

                    </div>
                </div>

            </section>






            <!-- SLOTS & BOOKINGS -->
            <section v-else-if="activeSection === 'slots'">

                <!-- TABS -->
                <div class="d-flex gap-2 mb-4 flex-wrap">

                    <button class="btn" :class="slotTab === 'slots' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="slotTab = 'slots'; fetchSlots('active')">
                        Manage Slots
                    </button>

                    <button class="btn" :class="slotTab === 'bookings' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="slotTab = 'bookings'; fetchBookings('active')">
                        Student Bookings
                    </button>

                    <button class="btn" :class="slotTab === 'bookingHistory' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="slotTab = 'bookingHistory'; fetchBookings('history')">
                        Student Booking History
                    </button>

                    <button class="btn" :class="slotTab === 'slotHistory' ? 'btn-primary' : 'btn-outline-secondary'"
                        @click="slotTab = 'slotHistory'; fetchSlots('history')">
                        Slot History
                    </button>

                </div>

                <!-- MANAGE SLOTS / SLOT HISTORY -->
                <div v-if="slotTab === 'slots' || slotTab === 'slotHistory'">

                    <h4 class="mb-3">
                        {{ slotTab === 'slots' ? 'Manage Slots' : 'Slot History' }}
                    </h4>

                    <!-- SEARCH AND FILTER -->
                    <div class="slots-search-panel">
                        <div class="row g-3">

                            <div class="col-md-6">
                                <label class="form-label">Search</label>
                                <input type="text" class="form-control" v-model="slotSearch" @keyup.enter="searchSlots"
                                    placeholder="Search examination or examiner">
                            </div>

                            <div class="col-md-4">
                                <label class="form-label">Slot Status</label>
                                <select class="form-select" v-model="slotStatus">
                                    <option value="">All Statuses</option>
                                    <option value="Available">Available</option>
                                    <option value="Full">Full</option>
                                    <option value="Cancelled">Cancelled</option>
                                    <option value="Completed">Completed</option>
                                </select>
                            </div>

                            <div class="col-md-2 d-flex align-items-end">
                                <button class="btn btn-primary w-100" @click="searchSlots">
                                    Search
                                </button>
                            </div>

                        </div>
                    </div>

                    <!-- LOADING -->
                    <div v-if="loadingSlots" class="text-center p-4">
                        Loading slots...
                    </div>

                    <!-- ERROR -->
                    <div v-else-if="slotError" class="alert alert-danger">
                        {{ slotError }}
                    </div>

                    <!-- SLOT TABLE -->
                    <div v-else class="content-card table-responsive">

                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Examination</th>
                                    <th>Course</th>
                                    <th>Examiner</th>
                                    <th>Date</th>
                                    <th>Time</th>
                                    <th>Capacity</th>
                                    <th>Available Seats</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>

                                <tr v-for="slot in slots" :key="slot.id">

                                    <td>{{ slot.examination_name }}</td>
                                    <td>{{ slot.course_name }}</td>
                                    <td>{{ slot.examiner_name }}</td>
                                    <td>{{ formatDate(slot.date) }}</td>

                                    <td>
                                        {{ formatTime(slot.start_time) }} -
                                        {{ formatTime(slot.end_time) }}
                                    </td>

                                    <td>{{ slot.maximum_student_capacity }}</td>
                                    <td>{{ slot.available_seats }}</td>

                                    <td>
                                        <span class="badge" :class="{
                                            'bg-success': slot.status === 'Available',
                                            'bg-danger': slot.status === 'Full',
                                            'bg-secondary': slot.status === 'Cancelled',
                                            'bg-dark': slot.status === 'Completed'
                                        }">
                                            {{ slot.status }}
                                        </span>
                                    </td>

                                    <td>
                                        <button class="btn btn-sm btn-outline-primary me-2"
                                            @click.stop="viewSlot(slot)">
                                            View
                                        </button>

                                        <button v-if="slotTab === 'slots'" class="btn btn-sm btn-outline-danger"
                                            :disabled="slot.status === 'Cancelled' || slot.status === 'Completed'"
                                            @click="cancelSlot(slot)">
                                            Cancel
                                        </button>
                                    </td>

                                </tr>

                                <tr v-if="slots.length === 0">
                                    <td colspan="9" class="text-center py-4">
                                        No examination slots found.
                                    </td>
                                </tr>

                            </tbody>

                        </table>
                    </div>

                </div>

                <!-- STUDENT BOOKINGS / BOOKING HISTORY -->
                <div v-else-if="slotTab === 'bookings' || slotTab === 'bookingHistory'">

                    <h4 class="mb-3">
                        {{ slotTab === 'bookings' ? 'Student Bookings' : 'Student Booking History' }}
                    </h4>

                    <div v-if="loadingBookings" class="text-center p-4">
                        Loading bookings...
                    </div>

                    <div v-else-if="bookingError" class="alert alert-danger">
                        {{ bookingError }}
                    </div>

                    <div v-else class="content-card table-responsive">

                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Student</th>
                                    <th>Student ID</th>
                                    <th>Examination</th>
                                    <th>Course</th>
                                    <th>Examiner</th>
                                    <th>Date</th>
                                    <th>Time</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>

                                <tr v-for="booking in bookings" :key="booking.id">

                                    <td>{{ booking.student_name }}</td>
                                    <td>{{ booking.student_roll_number || booking.student_id }}</td>
                                    <td>{{ booking.examination_name }}</td>
                                    <td>{{ booking.course_name }}</td>
                                    <td>{{ booking.examiner_name }}</td>
                                    <td>{{ formatDate(booking.date) }}</td>

                                    <td>
                                        {{ formatTime(booking.start_time) }} -
                                        {{ formatTime(booking.end_time) }}
                                    </td>

                                    <td>
                                        <span class="badge" :class="booking.booking_status === 'Cancelled'
                                            ? 'bg-secondary'
                                            : 'bg-success'">
                                            {{ booking.booking_status === 'Cancelled'
                                                ? (booking.cancellation_source
                                                    ? `Cancelled by ${booking.cancellation_source}`
                                                    : 'Cancelled')
                                                : booking.booking_status }}
                                        </span>
                                    </td>

                                    <td>
                                        <button class="btn btn-sm btn-outline-primary me-2"
                                            @click="viewBooking(booking)">
                                            View
                                        </button>

                                        <template v-if="slotTab === 'bookings'">

                                            <button class="btn btn-sm btn-outline-secondary me-2"
                                                :disabled="booking.booking_status !== 'Booked'"
                                                @click="openReschedule(booking)">
                                                Reschedule
                                            </button>

                                            <button class="btn btn-sm btn-outline-danger"
                                                :disabled="booking.booking_status !== 'Booked'"
                                                @click="cancelBooking(booking)">
                                                Cancel
                                            </button>

                                        </template>
                                    </td>

                                </tr>

                                <tr v-if="bookings.length === 0">
                                    <td colspan="9" class="text-center py-4">
                                        No student bookings found.
                                    </td>
                                </tr>

                            </tbody>

                        </table>
                    </div>

                </div>
                <!-- RESCHEDULE MODAL -->
                <div v-if="showRescheduleModal && selectedBooking" class="booking-modal-overlay"
                    @click.self="showRescheduleModal = false">

                    <div class="booking-modal">

                        <form @submit.prevent="rescheduleBooking">

                            <div class="booking-modal-header">
                                <h5>Reschedule Booking</h5>
                                <button type="button" class="booking-modal-close" @click="showRescheduleModal = false">
                                    &times;
                                </button>
                            </div>

                            <div class="booking-modal-body">

                                <p>
                                    Student:
                                    <strong>{{ selectedBooking.student_name }}</strong>
                                </p>

                                <label class="form-label">Select New Slot</label>

                                <select class="form-select" v-model="newSlotId" required>
                                    <option value="">Choose a slot</option>

                                    <option v-for="slot in availableSlots" :key="slot.id" :value="slot.id">

                                        {{ formatDate(slot.date) }} |
                                        {{ formatTime(slot.start_time) }} -
                                        {{ formatTime(slot.end_time) }} |
                                        {{ slot.examiner_name }} |
                                        {{ slot.available_seats }} seats available

                                    </option>
                                </select>

                                <p v-if="availableSlots.length === 0" class="text-muted mt-2">
                                    No alternative slots are available.
                                </p>

                                <p v-if="actionError" class="text-danger mt-2">
                                    {{ actionError }}
                                </p>

                            </div>

                            <div class="booking-modal-footer">
                                <button type="button" class="btn btn-secondary" @click="showRescheduleModal = false">
                                    Cancel
                                </button>

                                <button type="submit" class="btn btn-primary"
                                    :disabled="savingAction || availableSlots.length === 0">
                                    {{ savingAction ? "Saving..." : "Confirm Reschedule" }}
                                </button>
                            </div>

                        </form>

                    </div>
                </div>




            </section>


            <!-- GLOBAL SLOT DETAILS MODAL -->
            <div v-if="showSlotDetailsModal && selectedSlot" class="slot-details-overlay"
                @click.self="showSlotDetailsModal = false">

                <div class="slot-details-modal">

                    <div class="slot-details-header">
                        <h5>Slot Details</h5>
                        <button class="slot-details-close" @click="showSlotDetailsModal = false">
                            &times;
                        </button>
                    </div>

                    <div class="slot-details-body">

                        <div class="slot-details-grid">
                            <div>
                                <span>Examination</span>
                                <strong>{{ selectedSlot.examination_name }}</strong>
                            </div>

                            <div>
                                <span>Course</span>
                                <strong>{{ selectedSlot.course_name }}</strong>
                            </div>

                            <div>
                                <span>Examiner</span>
                                <strong>{{ selectedSlot.examiner_name }}</strong>
                            </div>

                            <div>
                                <span>Date</span>
                                <strong>{{ formatDate(selectedSlot.date) }}</strong>
                            </div>

                            <div>
                                <span>Time</span>
                                <strong>
                                    {{ formatTime(selectedSlot.start_time) }}
                                    - {{ formatTime(selectedSlot.end_time) }}
                                </strong>
                            </div>

                            <div>
                                <span>Capacity</span>
                                <strong>{{ selectedSlot.maximum_student_capacity }}</strong>
                            </div>

                            <div>
                                <span>Available Seats</span>
                                <strong>{{ selectedSlot.available_seats }}</strong>
                            </div>

                            <div>
                                <span>Status</span>
                                <strong>{{ selectedSlot.status }}</strong>
                            </div>
                        </div>

                        <div class="slot-bookings-section">
                            <h6>Student Bookings</h6>

                            <p v-if="!selectedSlot.bookings ||
                                selectedSlot.bookings.length === 0">
                                No bookings found.
                            </p>

                            <div v-for="booking in selectedSlot.bookings" :key="booking.id" class="slot-booking-item">

                                <strong>{{ booking.student_name }}</strong>
                                <span>{{ booking.status }}</span>

                            </div>
                        </div>

                    </div>

                    <div class="slot-details-footer">
                        <button class="btn btn-luxe-edit" @click="showSlotDetailsModal = false">
                            Close
                        </button>
                    </div>

                </div>
            </div>

            <!-- GLOBAL BOOKING DETAILS MODAL -->
            <div v-if="showBookingDetailsModal && selectedBooking" class="booking-modal-overlay"
                @click.self="showBookingDetailsModal = false">

                <div class="booking-modal">

                    <div class="booking-modal-header">
                        <h5>Booking Details</h5>

                        <button class="booking-modal-close" @click="showBookingDetailsModal = false">
                            &times;
                        </button>
                    </div>

                    <div class="booking-modal-body">

                        <div class="booking-details-grid">

                            <div>
                                <span>Student</span>
                                <strong>{{ selectedBooking.student_name }}</strong>
                            </div>

                            <div>
                                <span>Email</span>
                                <strong>{{ selectedBooking.student_email }}</strong>
                            </div>

                            <div>
                                <span>Examination</span>
                                <strong>{{ selectedBooking.examination_name }}</strong>
                            </div>

                            <div>
                                <span>Course</span>
                                <strong>{{ selectedBooking.course_name }}</strong>
                            </div>

                            <div>
                                <span>Examiner</span>
                                <strong>{{ selectedBooking.examiner_name }}</strong>
                            </div>

                            <div>
                                <span>Date</span>
                                <strong>{{ formatDate(selectedBooking.date) }}</strong>
                            </div>

                            <div>
                                <span>Time</span>
                                <strong>
                                    {{ formatTime(selectedBooking.start_time) }}
                                    - {{ formatTime(selectedBooking.end_time) }}
                                </strong>
                            </div>

                            <div>
                                <span>Status</span>
                                <strong>
                                    {{ selectedBooking.booking_status || selectedBooking.status }}
                                </strong>
                            </div>

                        </div>

                        <div class="booking-history-section">

                            <h6>Booking History</h6>

                            <div v-if="!selectedBooking.history ||
                                selectedBooking.history.length === 0">
                                No changes recorded.
                            </div>

                            <div v-for="(item, index) in selectedBooking.history" :key="index"
                                class="booking-history-item">

                                <strong>{{ item.action }}</strong>

                                <span>{{ formatDateTime(item.changed_at) }}</span>

                            </div>

                        </div>

                    </div>

                    <div class="booking-modal-footer">
                        <button class="btn btn-luxe-edit" @click="showBookingDetailsModal = false">
                            Close
                        </button>
                    </div>

                </div>
            </div>



            <!-- ADMIN RESULTS -->
            <section v-else-if="activeSection === 'results'">

                <div class="d-flex justify-content-between align-items-center mb-3">
                    <div>
                        <h5>Evaluation Review</h5>
                        <p class="text-muted mb-0">
                            Review examiner evaluations and publish student results.
                        </p>
                    </div>

                    <button class="btn btn-outline-primary" type="button" @click="fetchResults"
                        :disabled="loadingResults">
                        {{ loadingResults ? "Refreshing..." : "Refresh" }}
                    </button>
                </div>

                <div class="content-card">

                    <div v-if="loadingResults" class="text-center py-4">
                        Loading evaluations...
                    </div>

                    <div v-else-if="resultsError" class="alert alert-danger">
                        {{ resultsError }}
                    </div>

                    <div v-else-if="results.length === 0" class="text-center py-5">
                        <h6>No evaluations found</h6>
                        <p class="text-muted mb-0">
                            Evaluations submitted by Examiners will appear here.
                        </p>
                    </div>

                    <div v-else class="table-responsive">

                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Student</th>
                                    <th>Examination</th>
                                    <th>Examiner</th>
                                    <th>Date</th>
                                    <th>Marks</th>
                                    <th>Status</th>
                                    <th>Action</th>
                                </tr>
                            </thead>

                            <tbody>

                                <tr v-for="result in results" :key="result.id">

                                    <td>
                                        <strong>{{ result.student_name }}</strong>
                                        <small class="d-block text-muted">
                                            {{ result.roll_number }}
                                        </small>
                                    </td>

                                    <td>
                                        {{ result.examination_name }}
                                        <small class="d-block text-muted">
                                            {{ result.course_name }}
                                        </small>
                                    </td>

                                    <td>{{ result.examiner_name }}</td>

                                    <td>{{ result.date }}</td>

                                    <td>
                                        {{ result.total_marks }} /
                                        {{ result.maximum_marks }}
                                    </td>

                                    <td>
                                        <span class="badge" :class="result.status === 'Published'
                                            ? 'bg-success'
                                            : 'bg-warning text-dark'">
                                            {{ result.status }}
                                        </span>
                                    </td>

                                    <td>
                                        <button type="button" class="btn btn-sm btn-luxe-edit me-2"
                                            @click="reviewEvaluation(result)">
                                            Review
                                        </button>

                                        <button v-if="result.status === 'Evaluated'" type="button"
                                            class="btn btn-sm btn-success" :disabled="publishingResultId === result.id"
                                            @click="publishResult(result)">
                                            {{
                                                publishingResultId === result.id
                                                    ? "Publishing..."
                                                    : "Publish"
                                            }}
                                        </button>
                                    </td>

                                </tr>

                            </tbody>

                        </table>

                    </div>

                </div>

                <!-- EVALUATION DETAILS MODAL -->
                <div v-if="selectedEvaluation" class="evaluation-modal-overlay" @click.self="selectedEvaluation = null">

                    <div class="evaluation-modal">

                        <div class="evaluation-modal-header">
                            <h5>Evaluation Details</h5>

                            <button class="evaluation-modal-close" @click="selectedEvaluation = null">
                                &times;
                            </button>
                        </div>

                        <div class="evaluation-modal-body">

                            <div class="evaluation-details-grid">

                                <div>
                                    <span>Student</span>
                                    <strong>{{ selectedEvaluation.student_name }}</strong>
                                </div>

                                <div>
                                    <span>Roll Number</span>
                                    <strong>{{ selectedEvaluation.roll_number || "N/A" }}</strong>
                                </div>

                                <div>
                                    <span>Examination</span>
                                    <strong>{{ selectedEvaluation.examination_name }}</strong>
                                </div>

                                <div>
                                    <span>Examiner</span>
                                    <strong>{{ selectedEvaluation.examiner_name }}</strong>
                                </div>

                                <div>
                                    <span>Total Marks</span>
                                    <strong>
                                        {{ selectedEvaluation.total_marks }} /
                                        {{ selectedEvaluation.maximum_marks }}
                                    </strong>
                                </div>

                                <div>
                                    <span>Status</span>
                                    <strong>{{ selectedEvaluation.status }}</strong>
                                </div>

                            </div>

                            <div class="evaluation-rubric-section">

                                <h6>Rubric-wise Evaluation</h6>

                                <div class="table-responsive">
                                    <table class="table table-bordered align-middle">
                                        <thead>
                                            <tr>
                                                <th>Criterion</th>
                                                <th>Marks Awarded</th>
                                                <th>Maximum Marks</th>
                                                <th>Weightage</th>
                                            </tr>
                                        </thead>

                                        <tbody>
                                            <tr v-for="(item, index) in selectedEvaluation.criteria" :key="index">
                                                <td>{{ item.criterion_name }}</td>
                                                <td>{{ item.marks_awarded }}</td>
                                                <td>{{ item.maximum_marks }}</td>
                                                <td>{{ item.weightage }}</td>
                                            </tr>

                                            <tr v-if="!selectedEvaluation.criteria ||
                                                selectedEvaluation.criteria.length === 0">
                                                <td colspan="4" class="text-center text-muted">
                                                    No rubric details available.
                                                </td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>

                            </div>

                            <div class="evaluation-remarks">
                                <h6>Examiner Remarks</h6>
                                <p>
                                    {{ selectedEvaluation.remarks || "No remarks provided." }}
                                </p>
                            </div>

                        </div>

                        <div class="evaluation-modal-footer">
                            <button class="btn btn-luxe-edit" @click="selectedEvaluation = null">
                                Close
                            </button>
                        </div>

                    </div>
                </div>

            </section>

            <!-- MANAGE STUDENTS -->
            <section v-else-if="activeSection === 'students'">

                <div class="content-card">

                    <div class="d-flex justify-content-between align-items-center flex-wrap gap-3 mb-3">
                        <div>
                            <h5 class="section-title mb-1">Manage Students</h5>
                            <p class="text-muted mb-0">
                                View profiles and manage student access.
                            </p>
                        </div>

                        <input v-model="studentSearch" type="text" class="form-control student-search-input"
                            placeholder="Search name, student ID, roll number or email...">
                    </div>

                    <div v-if="studentStatusError" class="alert alert-danger" role="alert">
                        {{ studentStatusError }}
                    </div>

                    <div v-if="loadingStudents" class="text-center py-4">
                        Loading students...
                    </div>

                    <div v-else-if="studentError" class="alert alert-danger">
                        {{ studentError }}
                    </div>

                    <div v-else-if="filteredStudents.length === 0" class="text-center text-muted py-4">
                        No students found.
                    </div>

                    <div v-else class="table-responsive">

                        <table class="table table-hover align-middle">

                            <thead>
                                <tr>
                                    <th>Student Name</th>
                                    <th>Student ID</th>
                                    <th>Roll Number</th>
                                    <th>Email</th>
                                    <th>Department</th>
                                    <th>Status</th>
                                    <th>Actions</th>
                                </tr>
                            </thead>

                            <tbody>
                                <tr v-for="student in filteredStudents" :key="student.id">

                                    <td>{{ student.name }}</td>
                                    <td>{{ student.id }}</td>
                                    <td>{{ student.roll_number }}</td>
                                    <td>{{ student.email }}</td>
                                    <td>{{ student.department }}</td>
                                    <td>
                                        <span class="badge" :class="student.is_active ? 'bg-success' : 'bg-secondary'">
                                            {{ student.is_active ? "Active" : "Blocked" }}
                                        </span>
                                    </td>
                                    <td>
                                        <div class="d-flex gap-2">
                                            <button type="button" class="btn btn-sm btn-luxe-edit"
                                                @click="viewStudent(student.id)">
                                                View
                                            </button>
                                            <button type="button" class="btn btn-sm text-nowrap"
                                                :class="student.is_active ? 'btn-outline-danger' : 'btn-outline-primary'"
                                                :disabled="updatingStudentId !== null" @click="updateStudentStatus(student)">
                                                {{ updatingStudentId === student.id ? "Updating…" : student.is_active ? "Block" : "Reactivate" }}
                                            </button>
                                        </div>
                                    </td>

                                </tr>
                            </tbody>

                        </table>

                    </div>
                </div>

            </section>

            <!-- ADMIN REPORTS -->
            <section v-else-if="activeSection === 'reports'">

                <div class="content-card">

                    <div class="d-flex justify-content-between align-items-center flex-wrap gap-3 mb-4">

                        <div>
                            <h5>Monthly Examination Report</h5>
                            <p class="text-muted mb-0">
                                Examination performance and activity statistics.
                            </p>
                        </div>

                        <button class="btn btn-primary" @click="downloadCurrentReport"
                            :disabled="downloadingReport || loadingReport || !monthlyReport">
                            {{ downloadingReport ? "Downloading..." : "Download Current Report" }}
                        </button>

                    </div>

                    <div v-if="loadingReport" class="text-center py-5">
                        Loading report...
                    </div>

                    <div v-else-if="reportError" class="alert alert-danger">
                        {{ reportError }}
                        <button class="btn btn-sm btn-outline-danger ms-2" @click="fetchMonthlyReport">
                            Retry
                        </button>
                    </div>

                    <div v-else-if="monthlyReport">

                        <div class="mb-4">
                            <h6 class="text-muted">Reporting Period</h6>
                            <h4>{{ monthlyReport.period }}</h4>
                        </div>

                        <div class="row g-3 mb-4">

                            <div class="col-md-6 col-xl-3">
                                <div class="stat-card">
                                    <h6>Examinations Conducted</h6>
                                    <h3>{{ monthlyReport.examinations_conducted }}</h3>
                                </div>
                            </div>

                            <div class="col-md-6 col-xl-3">
                                <div class="stat-card">
                                    <h6>Students Evaluated</h6>
                                    <h3>{{ monthlyReport.students_evaluated }}</h3>
                                </div>
                            </div>

                            <div class="col-md-6 col-xl-3">
                                <div class="stat-card">
                                    <h6>Completed Bookings</h6>
                                    <h3>{{ monthlyReport.completed_bookings }}</h3>
                                </div>
                            </div>

                            <div class="col-md-6 col-xl-3">
                                <div class="stat-card">
                                    <h6>Pending Evaluations</h6>
                                    <h3>{{ monthlyReport.pending_evaluations }}</h3>
                                </div>
                            </div>

                        </div>

                        <h6 class="mb-3">Most Active Examiners</h6>

                        <div class="table-responsive">
                            <table class="table">
                                <thead>
                                    <tr>
                                        <th>Examiner</th>
                                        <th>Evaluations Completed</th>
                                    </tr>
                                </thead>

                                <tbody>
                                    <tr v-for="(examiner, index) in monthlyReport.top_examiners" :key="index">
                                        <td>{{ examiner.name }}</td>
                                        <td>{{ examiner.evaluations }}</td>
                                    </tr>

                                    <tr v-if="!monthlyReport.top_examiners ||
                                        monthlyReport.top_examiners.length === 0">
                                        <td colspan="2" class="text-center text-muted">
                                            No examiner activity found.
                                        </td>
                                    </tr>
                                </tbody>
                            </table>
                        </div>

                    </div>

                </div>

            </section>

            <!-- STUDENT PROFILE MODAL -->
            <div v-if="showStudentProfileModal" class="student-profile-overlay" @click.self="closeStudentProfile">
                <div class="student-profile-modal">

                    <div class="d-flex justify-content-between align-items-center mb-4">
                        <h5 class="mb-0">Student Profile</h5>

                        <button type="button" class="btn-close" @click="closeStudentProfile"></button>
                    </div>

                    <div v-if="loadingStudentProfile" class="text-center py-4">
                        Loading student profile...
                    </div>

                    <div v-else-if="studentProfileError" class="alert alert-danger">
                        {{ studentProfileError }}
                    </div>

                    <div v-else-if="selectedStudent" class="student-profile-grid">

                        <div class="student-profile-field">
                            <small>Student Name</small>
                            <strong>{{ selectedStudent.name }}</strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Student ID</small>
                            <strong>{{ selectedStudent.id }}</strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Roll Number</small>
                            <strong>{{ selectedStudent.roll_number }}</strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Email</small>
                            <strong>{{ selectedStudent.email }}</strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Department</small>
                            <strong>{{ selectedStudent.department }}</strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Account Status</small>
                            <strong>
                                {{ selectedStudent.is_active ? 'Active' : 'Inactive' }}
                            </strong>
                        </div>

                        <div class="student-profile-field">
                            <small>Registered On</small>
                            <strong>{{ formatDateTime(selectedStudent.created_at) }}</strong>
                        </div>

                    </div>

                    <div class="text-end mt-4">
                        <button type="button" class="btn btn-luxe-assign" @click="closeStudentProfile">
                            Close
                        </button>
                    </div>

                </div>
            </div>


    



        </main>

    </div>
</template>

<script>
import Announcements from "../components/Announcements.vue";
import { readWithRetry } from "../api/readWithRetry.js";

export default {
    name: "AdminDashboard",

    components: { Announcements },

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

            dashboardStats: {
                total_courses: 0,
                total_students: 0,
                total_examiners: 0,
                total_examinations: 0,
                total_bookings: 0,
                completed_examinations: 0,
                pending_evaluations: 0,
                published_results: 0
            },

            loadingDashboardStats: false,
            dashboardStatsError: "",

            dashboardOverview: {
                upcoming_examinations: [],
                booking_period_examinations: [],
                pending_evaluations: []
            },

            loadingDashboardOverview: false,
            dashboardOverviewError: "",


            // Course list
            courses: [],
            courseSearch: "",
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
            examinerSearch: "",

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
                { id: "announcements", label: "Announcements" },
                { id: "courses", label: "Courses" },
                { id: "examiners", label: "Examiners" },
                { id: "students", label: "Students" },
                { id: "examinations", label: "Examinations" },

                { id: "slots", label: "Slots & Bookings" },
                { id: "results", label: "Results" },
                { id: "reports", label: "Reports" }
            ],
            // Manage Students
            students: [],
            studentSearch: "",
            loadingStudents: false,
            studentError: "",
            studentStatusError: "",
            updatingStudentId: null,

            showStudentProfileModal: false,
            selectedStudent: null,
            loadingStudentProfile: false,
            studentProfileError: "",
            // Examiner list
            examiners: [],
            loadingExaminers: false,
            examinerError: "",
            // Examination page navigation
            examinationTab: "create",
            examinationStep: 1,
            description: "",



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
            },
            // Examination list
            examinations: [],
            examinationSearch: "",
            selectedExaminationPhase: "All",
            loadingExaminations: false,
            examinationError: "",

            // Add Examination

            savingExamination: false,
            addExaminationError: "",

            newExamination: {
                course_id: "",
                examination_name: "",
                examination_type: "Viva",
                duration: 60,
                maximum_marks: 100,
                slot_creation_start: "",
                slot_creation_end: "",
                slot_booking_start: "",
                slot_booking_end: ""
            },

            // Edit Examination
            showEditExaminationModal: false,
            updatingExamination: false,
            editExaminationError: "",

            editExaminationData: {
                id: null,
                course_id: "",
                examination_name: "",
                examination_type: "Viva",
                duration: 60,
                maximum_marks: 100,
                examination_date: "",
                slot_creation_start: "",
                slot_creation_end: "",
                slot_booking_start: "",
                slot_booking_end: "",
                examination_status: "Draft"
            },

            // Examiner assignment
            showAssignExaminerModal: false,
            selectedExamination: null,
            selectedExaminerIds: [],
            savingExaminerAssignment: false,
            assignExaminerError: "",

            // Manage Rubrics
            showRubricsModal: false,
            rubricExamination: null,
            rubricItems: [],
            savingRubrics: false,
            rubricError: "",

            // Slots & Bookings
            slotTab: "slots",

            slots: [],
            loadingSlots: false,
            slotError: "",
            slotSearch: "",
            slotStatus: "",

            bookings: [],
            loadingBookings: false,
            bookingError: "",

            // Slot and booking actions
            selectedSlot: null,
            selectedBooking: null,

            showSlotDetailsModal: false,
            showBookingDetailsModal: false,
            showRescheduleModal: false,

            availableSlots: [],
            newSlotId: "",

            actionError: "",
            savingAction: false,

            // Admin Results
            results: [],
            loadingResults: false,
            resultsError: "",

            selectedEvaluation: null,
            publishingResultId: null,

            // Admin Reports
            monthlyReport: null,
            loadingReport: false,
            reportError: "",
            downloadingReport: false,
        };
    },
    mounted() {
        this.refreshDashboard();
    },
    computed: {
        currentTitle() {
            const item = this.menuItems.find(
                item => item.id === this.activeSection
            );

            return item ? item.label : "Dashboard";
        },


        filteredCourses() {
            const search = this.courseSearch.toLowerCase().trim();

            return this.courses.filter(course =>
                (course.course_code || "").toLowerCase().includes(search) ||
                (course.course_name || "").toLowerCase().includes(search) ||
                (course.description || "").toLowerCase().includes(search)
            );
        },
        filteredStudents() {
            const search = this.studentSearch.toLowerCase().trim();

            return this.students.filter(student =>
                String(student.name || "").toLowerCase().includes(search) ||
                String(student.id || "").toLowerCase().includes(search) ||
                String(student.roll_number || "").toLowerCase().includes(search) ||
                String(student.email || "").toLowerCase().includes(search) ||
                String(student.department || "").toLowerCase().includes(search)
            );
        },
        filteredExaminers() {
            const search = this.examinerSearch.toLowerCase().trim();

            return this.examiners.filter(examiner =>
                (examiner.name || "").toLowerCase().includes(search) ||
                (examiner.email || "").toLowerCase().includes(search) ||
                (examiner.department || "").toLowerCase().includes(search)
            );
        },
        filteredExaminations() {
            return this.examinations.filter(exam => {
                const search = this.examinationSearch.toLowerCase();

                const matchesSearch =
                    (exam.course_name || "").toLowerCase().includes(search) ||
                    (exam.course_code || "").toLowerCase().includes(search) ||
                    (exam.examination_name || "").toLowerCase().includes(search);

                const phase = exam.phase || exam.examination_status;

                const matchesPhase =
                    this.selectedExaminationPhase === "All" ||
                    phase === this.selectedExaminationPhase;

                return matchesSearch && matchesPhase;
            });
        },

        draftExaminations() {
            return this.filteredExaminations.filter(
                exam => exam.examination_status === "Draft"
            );
        },

        onGoingexaminations() {
            return this.filteredExaminations.filter(
                exam => exam.examination_status !== "Draft"
            );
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
            if (newSection === "students") {
                this.fetchStudents();
            }
            if (newSection === "examinations") {
                this.loadExaminationTab();
            }
            if (newSection === "slots") {
                this.slotTab = "slots";
                this.fetchSlots();
            }
            if (newSection === "results") {
                this.selectedEvaluation = null;
                this.fetchResults();
            }
            if (newSection === "dashboard") {
                this.refreshDashboard();
            }
        }
    },


    methods: {
        formatDate(value) {
            if (!value) return "";

            const datePart = String(value).slice(0, 10);
            const [year, month, day] = datePart.split("-");

            if (!year || !month || !day) return value;

            return `${day}/${month}/${year}`;
        },

        formatTime(value) {
            if (!value) return "";

            const [hours, minutes] = value.split(":");
            const hour = Number(hours);

            if (Number.isNaN(hour)) return value;

            const period = hour >= 12 ? "PM" : "AM";
            const displayHour = hour % 12 || 12;

            return `${displayHour}:${minutes} ${period}`;
        },

        async refreshDashboard() {
            await Promise.all([
                this.fetchDashboardStats(),
                this.fetchDashboardOverview()
            ]);
        },

        loadExaminationTab() {
            this.fetchCourses();
            this.fetchExaminers();
            if (this.examinationTab === "list") this.fetchExaminations();
        },

        async fetchCourses() {
            if (this.loadingCourses) return;
            this.loadingCourses = true;
            this.courseError = "";

            try {
                const response = await readWithRetry(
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

        async fetchStudents() {
            this.loadingStudents = true;
            this.studentError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/students",
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load students.");
                }

                this.students = data.students || [];

            } catch (error) {
                console.error("Fetch students error:", error);
                this.studentError = error.message;

            } finally {
                this.loadingStudents = false;
            }
        },

        async updateStudentStatus(student) {
            if (this.updatingStudentId !== null) return;
            this.updatingStudentId = student.id;
            this.studentStatusError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/students/${student.id}/status`,
                    {
                        method: "PUT",
                        headers: { ...this.authHeaders(), "Content-Type": "application/json" },
                        body: JSON.stringify({ is_active: !student.is_active })
                    }
                );
                const data = await response.json();
                if (!response.ok) throw new Error(data.message || data.msg || "Failed to update student status.");

                this.students = this.students.map(entry =>
                    entry.id === student.id ? { ...entry, is_active: data.is_active } : entry
                );
            } catch (error) {
                this.studentStatusError = error.message;
            } finally {
                this.updatingStudentId = null;
            }
        },

        async viewStudent(studentId) {
            this.showStudentProfileModal = true;
            this.loadingStudentProfile = true;
            this.studentProfileError = "";
            this.selectedStudent = null;

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/students/${studentId}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load student profile.");
                }

                this.selectedStudent = data.student;

            } catch (error) {
                console.error("Student profile error:", error);
                this.studentProfileError = error.message;

            } finally {
                this.loadingStudentProfile = false;
            }
        },

        closeStudentProfile() {
            this.showStudentProfileModal = false;
            this.selectedStudent = null;
            this.studentProfileError = "";
        },

        async fetchExaminers() {
            if (this.loadingExaminers) return;
            this.loadingExaminers = true;
            this.examinerError = "";

            try {
                const response = await readWithRetry(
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

        async fetchExaminations() {
            if (this.loadingExaminations) return;
            this.loadingExaminations = true;
            this.examinationError = "";

            try {
                const response = await readWithRetry(
                    "http://localhost:5000/api/admin/examinations",
                    {
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load examinations");
                }

                this.examinations = data.examinations;

            } catch (error) {
                this.examinationError = error instanceof TypeError ? "Could not connect to load examinations." : error.message;
            } finally {
                this.loadingExaminations = false;
            }
        },
        // Create examination
        async createExamination() {
            this.savingExamination = true;
            this.addExaminationError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/examinations",
                    {
                        method: "POST",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(this.newExamination)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to create examination");
                }

                this.resetNewExamination();
                this.examinationTab = "list";
                await this.fetchExaminations();

            } catch (error) {
                this.addExaminationError = error.message;
            } finally {
                this.savingExamination = false;
            }
        },

        // Open Edit Examination modal
        openEditExamination(examination) {
            this.editExaminationError = "";

            const formatDate = (value) => {
                return value ? value.slice(0, 16) : "";
            };

            this.editExaminationData = {
                id: examination.id,
                course_id: examination.course_id,
                examination_name: examination.examination_name,
                examination_type: examination.examination_type,
                duration: examination.duration,
                maximum_marks: examination.maximum_marks,
                examination_date: examination.examination_date || "",
                slot_creation_start: formatDate(examination.slot_creation_start),
                slot_creation_end: formatDate(examination.slot_creation_end),
                slot_booking_start: formatDate(examination.slot_booking_start),
                slot_booking_end: formatDate(examination.slot_booking_end),
                examination_status: examination.examination_status
            };

            this.showEditExaminationModal = true;
        },

        // Close Edit Examination modal
        closeEditExaminationModal() {
            this.showEditExaminationModal = false;
            this.editExaminationError = "";
        },

        // Update examination
        async updateExamination() {
            this.updatingExamination = true;
            this.editExaminationError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examinations/${this.editExaminationData.id}`,
                    {
                        method: "PUT",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(this.editExaminationData)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to update examination");
                }

                this.closeEditExaminationModal();
                await this.fetchExaminations();

            } catch (error) {
                this.editExaminationError = error.message;
            } finally {
                this.updatingExamination = false;
            }
        },

        // Delete examination
        async deleteExamination(examination) {
            const confirmed = window.confirm(
                `Delete "${examination.examination_name}"?`
            );

            if (!confirmed) return;

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examinations/${examination.id}`,
                    {
                        method: "DELETE",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to delete examination");
                }

                await this.fetchExaminations();

            } catch (error) {
                window.alert(error.message);
            }
        },
        goToExaminationStep(step) {
            if (step === 2) {
                const exam = this.newExamination;

                if (
                    !exam.course_id ||
                    !exam.examination_name ||
                    !exam.duration ||
                    !exam.maximum_marks ||
                    !exam.slot_creation_start ||
                    !exam.slot_creation_end ||
                    !exam.slot_booking_start ||
                    !exam.slot_booking_end
                ) {
                    this.addExaminationError = "Please complete all required examination details.";
                    return;
                }

                if (exam.slot_creation_start >= exam.slot_creation_end) {
                    this.addExaminationError = "Slot creation end must be after its start.";
                    return;
                }

                if (exam.slot_booking_start >= exam.slot_booking_end) {
                    this.addExaminationError = "Slot booking end must be after its start.";
                    return;
                }

                // if (exam.slot_booking_start < exam.slot_creation_end) {
                if (exam.slot_booking_start < exam.slot_creation_end) {
                    this.addExaminationError = "Booking must start after slot creation ends.";
                    return;
                }
            }

            this.addExaminationError = "";
            this.examinationStep = step;
        },

        resetNewExamination() {
            this.addExaminationError = "";

            this.newExamination = {
                course_id: "",
                examination_name: "",
                examination_type: "Viva",
                duration: 60,
                maximum_marks: 100,
                examination_date: "",
                slot_creation_start: "",
                slot_creation_end: "",
                slot_booking_start: "",
                slot_booking_end: "",
                description: ""
            };
        },
        statusClass(status) {
            const classes = {
                "Draft": "status-draft",
                "Slot Creation": "status-slot-creation",
                "Booking Open": "status-booking-open",
                "Closed": "status-closed",
                "Completed": "status-completed"
            };

            return classes[status] || "status-draft";
        },
        openAssignExaminer(exam) {
            this.selectedExamination = exam;

            this.selectedExaminerIds = (exam.examiners || [])
                .map(examiner => examiner.id);

            this.assignExaminerError = "";
            this.showAssignExaminerModal = true;
        },

        async saveExaminerAssignment() {
            this.savingExaminerAssignment = true;
            this.assignExaminerError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/examinations/${this.selectedExamination.id}/examiners`,
                    {
                        method: "PUT",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            examiner_ids: this.selectedExaminerIds
                        })
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Assignment failed");
                }

                this.showAssignExaminerModal = false;
                await this.fetchExaminations();

            } catch (error) {
                this.assignExaminerError = error.message;
            } finally {
                this.savingExaminerAssignment = false;
            }
        },
        // Open Rubrics popup
        openManageRubrics(exam) {
            this.rubricExamination = exam;

            this.rubricItems = (exam.rubrics || []).map(rubric => ({
                criterion_name: rubric.criterion_name,
                maximum_marks: Number(rubric.maximum_marks),
                weightage: Number(rubric.weightage),
                description: rubric.description || ""
            }));

            this.rubricError = "";
            this.showRubricsModal = true;
        },

        // Add a new rubric criterion
        addRubric() {
            this.rubricItems.push({
                criterion_name: "",
                maximum_marks: 0,
                weightage: 0,
                description: ""
            });
        },

        // Remove a rubric criterion
        removeRubric(index) {
            this.rubricItems.splice(index, 1);
        },

        // Save Rubrics
        async saveRubrics() {
            const exam = this.rubricExamination;

            if (!exam) return;

            const totalMarks = this.rubricItems.reduce(
                (total, rubric) => total + Number(rubric.maximum_marks),
                0
            );

            const totalWeightage = this.rubricItems.reduce(
                (total, rubric) => total + Number(rubric.weightage),
                0
            );

            if (this.rubricItems.length === 0) {
                this.rubricError = "Add at least one rubric criterion.";
                return;
            }

            if (this.rubricItems.some(r =>
                !r.criterion_name.trim() ||
                Number(r.maximum_marks) <= 0 ||
                Number(r.weightage) <= 0
            )) {
                this.rubricError = "Enter a name and positive marks and weightage for every criterion.";
                return;
            }

            if (Math.abs(totalMarks - Number(exam.maximum_marks)) > 0.001) {
                this.rubricError = `Rubric marks must total ${exam.maximum_marks}. Current total: ${totalMarks}.`;
                return;
            }

            if (Math.abs(totalWeightage - 100) > 0.001) {
                this.rubricError = `Weightage must total 100%. Current total: ${totalWeightage}%.`;
                return;
            }

            this.savingRubrics = true;
            this.rubricError = "";

            try {
                const payload = {
                    course_id: exam.course_id,
                    examination_name: exam.examination_name,
                    examination_type: exam.examination_type,
                    duration: exam.duration,
                    maximum_marks: exam.maximum_marks,
                    slot_creation_start: exam.slot_creation_start,
                    slot_creation_end: exam.slot_creation_end,
                    slot_booking_start: exam.slot_booking_start,
                    slot_booking_end: exam.slot_booking_end,
                    examination_status: exam.examination_status,

                    // Preserve existing examiner assignments
                    examiner_ids: (exam.examiners || []).map(e => e.id),

                    rubrics: this.rubricItems.map(rubric => ({
                        criterion_name: rubric.criterion_name.trim(),
                        maximum_marks: Number(rubric.maximum_marks),
                        weightage: Number(rubric.weightage),
                        description: rubric.description.trim()
                    }))
                };

                const response = await fetch(
                    `http://localhost:5000/api/admin/examinations/${exam.id}`,
                    {
                        method: "PUT",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(payload)
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to save rubrics.");
                }

                this.showRubricsModal = false;
                await this.fetchExaminations();

            } catch (error) {
                this.rubricError = error.message;
            } finally {
                this.savingRubrics = false;
            }
        },

        // Fetch all examination slots

        async fetchSlots(view = "active") {
            this.loadingSlots = true;
            this.slotError = "";

            try {
                const params = new URLSearchParams();

                params.append("view", view);

                if (this.slotSearch.trim()) {
                    params.append("search", this.slotSearch.trim());
                }

                if (this.slotStatus) {
                    params.append("status", this.slotStatus);
                }

                const response = await fetch(
                    `http://localhost:5000/api/admin/slots?${params.toString()}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load slots");
                }

                this.slots = data.slots;

            } catch (error) {
                this.slotError = error.message;
            } finally {
                this.loadingSlots = false;
            }
        },

        async fetchBookings(view = "active") {
            this.loadingBookings = true;
            this.bookingError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/bookings?view=${view}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load bookings");
                }

                this.bookings = data.bookings;

            } catch (error) {
                this.bookingError = error.message;
            } finally {
                this.loadingBookings = false;
            }
        },


        async viewSlot(slot) {
            console.log("View button clicked:", slot);

            this.actionError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/slots/${slot.id}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                console.log("Slot details response:", data);

                if (!response.ok) {
                    throw new Error(data.message || "Unable to load slot");
                }

                this.selectedSlot = data.slot;
                this.showSlotDetailsModal = true;

            } catch (error) {
                console.error("View slot error:", error);
                alert(error.message);
            }
        },

        async viewBooking(booking) {
            this.actionError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/bookings/${booking.id}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Unable to load booking");
                }

                this.selectedBooking = data.booking;
                this.showBookingDetailsModal = true;

            } catch (error) {
                alert(error.message);
            }
        },

        async cancelSlot(slot) {
            if (!confirm(`Cancel the slot for ${slot.examination_name}? Its active bookings will also be cancelled.`)) {
                return;
            }

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/slots/${slot.id}/cancel`,
                    {
                        method: "PUT",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Unable to cancel slot");
                }

                alert(data.message);
                await this.fetchSlots();
                await this.fetchBookings();

            } catch (error) {
                alert(error.message);
            }
        },

        async cancelBooking(booking) {
            if (!confirm(`Cancel the booking for ${booking.student_name}?`)) {
                return;
            }

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/bookings/${booking.id}/cancel`,
                    {
                        method: "PUT",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Unable to cancel booking");
                }

                alert(data.message);
                await this.fetchBookings();
                await this.fetchSlots();

            } catch (error) {
                alert(error.message);
            }
        },

        async openReschedule(booking) {
            this.selectedBooking = booking;
            this.newSlotId = "";
            this.actionError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/slots?examination_id=${booking.examination_id}`,
                    { headers: this.authHeaders() }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Unable to load available slots");
                }

                this.availableSlots = data.slots.filter(slot =>
                    slot.id !== booking.slot_id &&
                    slot.status === "Available" &&
                    slot.available_seats > 0
                );

                this.showRescheduleModal = true;

            } catch (error) {
                alert(error.message);
            }
        },

        async rescheduleBooking() {
            if (!this.newSlotId) {
                this.actionError = "Please select a new slot.";
                return;
            }

            this.savingAction = true;
            this.actionError = "";

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/bookings/${this.selectedBooking.id}/reschedule`,
                    {
                        method: "PUT",
                        headers: {
                            ...this.authHeaders(),
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify({
                            slot_id: Number(this.newSlotId)
                        })
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Unable to reschedule booking");
                }

                this.showRescheduleModal = false;

                await this.fetchBookings();
                await this.fetchSlots();

                alert(data.message);

            } catch (error) {
                this.actionError = error.message;
            } finally {
                this.savingAction = false;
            }
        },

        async fetchResults() {
            this.loadingResults = true;
            this.resultsError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/results",
                    {
                        method: "GET",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Failed to load evaluations."
                    );
                }

                this.results = data.results || [];

                if (this.selectedEvaluation) {
                    this.selectedEvaluation =
                        this.results.find(
                            item => item.id === this.selectedEvaluation.id
                        ) || null;
                }

            } catch (error) {
                this.resultsError = error.message;

            } finally {
                this.loadingResults = false;
            }
        },

        reviewEvaluation(result) {
            this.selectedEvaluation = result;
        },

        async publishResult(result) {
            if (result.status !== "Evaluated") return;

            const confirmed = window.confirm(
                `Publish the result for ${result.student_name}?`
            );

            if (!confirmed) return;

            this.publishingResultId = result.id;

            try {
                const response = await fetch(
                    `http://localhost:5000/api/admin/results/${result.id}/publish`,
                    {
                        method: "PUT",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Failed to publish result."
                    );
                }

                alert(data.message);

                await this.fetchResults();

            } catch (error) {
                alert(error.message);

            } finally {
                this.publishingResultId = null;
            }
        },

        async fetchDashboardStats() {
            this.loadingDashboardStats = true;
            this.dashboardStatsError = "";

            try {
                const response = await readWithRetry(
                    "http://localhost:5000/api/admin/dashboard/stats",
                    {
                        method: "GET",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Failed to load dashboard statistics."
                    );
                }

                this.dashboardStats = data.stats;

            } catch (error) {
                console.error("Dashboard statistics error:", error);
                this.dashboardStatsError = error.message;

            } finally {
                this.loadingDashboardStats = false;
            }
        },


        async fetchDashboardOverview() {
            this.loadingDashboardOverview = true;
            this.dashboardOverviewError = "";

            try {
                const response = await readWithRetry(
                    "http://localhost:5000/api/admin/dashboard/overview",
                    {
                        method: "GET",
                        headers: this.authHeaders()
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(
                        data.message || "Failed to load dashboard overview."
                    );
                }

                this.dashboardOverview = {
                    upcoming_examinations: data.upcoming_examinations || [],
                    booking_period_examinations: data.booking_period_examinations || [],
                    pending_evaluations: data.pending_evaluations || []
                };

            } catch (error) {
                console.error("Dashboard overview error:", error);
                this.dashboardOverviewError = error.message;

            } finally {
                this.loadingDashboardOverview = false;
            }
        },

        searchSlots() {
            const view = this.slotTab === "slotHistory"
                ? "history"
                : "active";

            this.fetchSlots(view);
        },

        formatDateTime(value) {
            if (!value) return "-";

            const date = new Date(value);

            if (isNaN(date.getTime())) return value;

            return date.toLocaleString("en-IN", {
                day: "2-digit",
                month: "2-digit",
                year: "numeric",
                hour: "2-digit",
                minute: "2-digit",
                hour12: true
            });
        },

        async fetchMonthlyReport() {
            this.loadingReport = true;
            this.reportError = "";

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/reports/current",
                    {
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                const data = await response.json();

                if (!response.ok) {
                    throw new Error(data.message || "Failed to load report");
                }

                this.monthlyReport = data.report;

            } catch (error) {
                this.reportError = error.message;
            } finally {
                this.loadingReport = false;
            }
        },

        async downloadCurrentReport() {
            this.downloadingReport = true;

            try {
                const response = await fetch(
                    "http://localhost:5000/api/admin/reports/current/download",
                    {
                        headers: {
                            Authorization: `Bearer ${this.token}`
                        }
                    }
                );

                if (!response.ok) {
                    throw new Error("Failed to download report");
                }

                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);

                const link = document.createElement("a");
                link.href = url;
                link.download = "Current_Month_Examination_Report.pdf";

                document.body.appendChild(link);
                link.click();
                link.remove();

                window.URL.revokeObjectURL(url);

            } catch (error) {
                alert(error.message);
            } finally {
                this.downloadingReport = false;
            }
        },


    }

};
</script>
