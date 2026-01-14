(function () {
    // -------------------- GLOBAL CONFIG --------------------
    window.API_BASE_URL = window.API_BASE_URL || '/api';

    // -------------------- ALERT SYSTEM --------------------
    if (!window.EDUAlertSystemInitialized) {
        window.EDUAlertSystemInitialized = true;

        window.showAlert = function (message, type = 'info', duration = 5000) {
            console.log(`Showing alert: ${message} (${type})`);
            let container = document.getElementById('edu-alert-container');
            if (!container && document.body) {
                container = document.createElement('div');
                container.id = 'edu-alert-container';
                container.style.cssText = 'position: fixed; top: 1.5rem; right: 1.5rem; z-index: 9999; display: flex; flex-direction: column; gap: 0.75rem; pointer-events: none;';
                document.body.appendChild(container);
            }
            if (!container) return;

            const alertDiv = document.createElement('div');
            alertDiv.style.pointerEvents = 'auto';
            alertDiv.className = `alert alert-${type} p-4 rounded-lg shadow-lg max-w-sm transform transition-all duration-300 ease-out opacity-0 translate-x-10`;
            alertDiv.innerHTML = `
                <div class="flex items-center justify-between" style="min-width: 280px;">
                    <div class="flex items-center gap-3">
                        <div class="alert-icon-wrapper" style="width: 24px; height: 24px; border-radius: 50%; display: flex; align-items: center; justify-content: center; background: rgba(255,255,255,0.2);">
                            <span>${type === 'success' ? '✓' : type === 'error' ? '✕' : 'ℹ'}</span>
                        </div>
                        <p class="text-sm font-semibold">${message}</p>
                    </div>
                    <button class="text-white hover:text-gray-200 transition-colors ml-4" onclick="window.removeAlert(this.parentElement.parentElement)">
                        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5">
                            <path d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>
            `;

            if (type === 'success') {
                alertDiv.style.background = '#10B981';
                alertDiv.style.color = '#FFFFFF';
                alertDiv.style.borderLeft = '4px solid #059669';
            } else if (type === 'error') {
                alertDiv.style.background = '#EF4444';
                alertDiv.style.color = '#FFFFFF';
                alertDiv.style.borderLeft = '4px solid #DC2626';
            } else {
                alertDiv.style.background = '#3B82F6';
                alertDiv.style.color = '#FFFFFF';
                alertDiv.style.borderLeft = '4px solid #2563EB';
            }

            container.appendChild(alertDiv);
            requestAnimationFrame(() => {
                alertDiv.classList.remove('opacity-0', 'translate-x-10');
                alertDiv.classList.add('opacity-100', 'translate-x-0');
            });
            setTimeout(() => window.removeAlert(alertDiv), duration);
        };

        window.removeAlert = function (element) {
            if (!element) return;
            element.classList.add('opacity-0', 'translate-x-10');
            setTimeout(() => {
                if (element.parentElement) element.remove();
            }, 300);
        };
    }

    // Internal aliases (scoped within IIFE)
    const showAlert = window.showAlert;
    const removeAlert = window.removeAlert;
    const API_BASE_URL = window.API_BASE_URL;

    // -------------------- UTILITY FUNCTIONS --------------------
    function setLoading(button, loading = true) {
        if (loading) {
            button.disabled = true;
            button.dataset.originalText = button.innerHTML;
            button.innerHTML = '<span class="spinner"></span> Loading...';
        } else {
            button.disabled = false;
            button.innerHTML = button.dataset.originalText || 'Submit';
        }
    }

    // -------------------- AJAX HELPER --------------------
    async function apiRequest(endpoint, options = {}) {
        const cleanEndpoint = endpoint.startsWith('/api') ? endpoint.substring(4) : endpoint;
        const url = `${API_BASE_URL}${cleanEndpoint}`;
        const config = { headers: { ...options.headers }, ...options };
        if (options.body && !(options.body instanceof FormData)) {
            config.headers['Content-Type'] = 'application/json';
            if (typeof options.body !== 'string') config.body = JSON.stringify(options.body);
        }
        const sessionData = localStorage.getItem('edutech_session') || sessionStorage.getItem('edutech_session');
        if (sessionData) {
            try {
                const session = JSON.parse(sessionData);
                if (session.token) config.headers['Authorization'] = `Bearer ${session.token}`;
            } catch (e) { }
        }
        try {
            const response = await fetch(url, config);
            if (response.status === 401) {
                console.warn("Session expired or unauthorized (401). Redirecting to login.");
                localStorage.removeItem('edutech_session');
                sessionStorage.removeItem('edutech_session');
                window.location.href = '/user_login.html?redirected=true';
                return;
            }
            if (response.status === 403) {
                console.error(`Permission Denied (403) for ${endpoint}`);
                const errorData = await response.json().catch(() => ({}));
                console.error("403 Detail:", errorData);
                if (options.showError !== false) {
                    showAlert(errorData.error || 'You do not have permission to access this resource.', 'error');
                }
                throw new Error(errorData.error || 'Forbidden');
            }
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || `HTTP error! status: ${response.status}`);
            return data;
        } catch (error) {
            if (options.showError !== false) showAlert(error.message, 'error');
            throw error;
        }
    }

    // -------------------- RBAC HELPER --------------------
    function checkRole(requiredRole, redirectUrl = '/user_login.html') {
        const sessionData = localStorage.getItem('edutech_session') || sessionStorage.getItem('edutech_session');
        if (!sessionData) {
            window.location.href = redirectUrl;
            return false;
        }
        try {
            const session = JSON.parse(sessionData);
            if (!session.user || session.user.role !== requiredRole) {
                console.error(`Role mismatch. Required: ${requiredRole}, Found: ${session.user ? session.user.role : 'None'}`);
                // Redirect based on current role if available
                if (session.user && session.user.role === 'student') window.location.href = '/student_dashboard.html';
                else if (session.user && session.user.role === 'teacher') window.location.href = '/teacher_dashboard.html';
                else if (session.user && session.user.role === 'admin') window.location.href = '/admin_control_panel.html';
                else window.location.href = redirectUrl;
                return false;
            }
            return true;
        } catch (e) {
            window.location.href = redirectUrl;
            return false;
        }
    }

    // -------------------- AUTH FUNCTIONS --------------------
    async function login(email, password) {
        const data = await apiRequest('/login', { method: 'POST', body: { email, password } });
        const sessionData = { user: data.user, token: data.token, loginTime: new Date().toISOString() };
        localStorage.setItem('edutech_session', JSON.stringify(sessionData));
        localStorage.setItem('token', data.token);
        localStorage.setItem('user', JSON.stringify(data.user));
        showAlert('Login successful!', 'success');
        return data;
    }

    async function getMe() {
        const data = await apiRequest('/me');
        if (data) {
            const sessionData = JSON.parse(localStorage.getItem('edutech_session') || '{}');
            sessionData.user = data;
            localStorage.setItem('edutech_session', JSON.stringify(sessionData));
            localStorage.setItem('user', JSON.stringify(data));
        }
        return data;
    }

    async function register(userData) {
        const data = await apiRequest('/register', { method: 'POST', body: userData });
        showAlert('Registration successful!', 'success');
        return data;
    }

    async function logout() {
        try {
            // Inform server to revoke this session's tokens
            await apiRequest('/logout', { method: 'POST', showError: false });
        } catch (e) {
            // Ignore errors and still clear client session
            console.warn('Server logout failed or unavailable', e);
        }

        localStorage.removeItem('edutech_session');
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        sessionStorage.removeItem('edutech_session');
        sessionStorage.removeItem('token');
        sessionStorage.removeItem('user');
        window.location.href = 'user_login.html';
    }

    // -------------------- LESSON & QUIZ FUNCTIONS --------------------
    async function getLessons(grade = null) {
        return await apiRequest('/student/lessons');
    }

    async function getLesson(lessonId) {
        return await apiRequest(`/lessons/${lessonId}`);
    }

    async function getQuizzes() {
        return await apiRequest('/student/quizzes');
    }

    async function getQuizAttempts() {
        return await apiRequest('/student/quizzes/attempts');
    }

    async function getStudentDashboard() {
        return await apiRequest('/student/dashboard');
    }

    async function updateProfile(userId, updates) {
        return await apiRequest('/profile', {
            method: 'PUT',
            body: updates
        });
    }

    async function updateProgress(lessonId, progressData) {
        return await apiRequest('/progress', {
            method: 'POST',
            body: JSON.stringify({ lesson_id: lessonId, ...progressData })
        });
    }

    async function markLessonAsViewed(lessonId) {
        return await apiRequest(`/student/lessons/${lessonId}/view`, { method: 'POST' });
    }

    async function getProgress(userId) {
        return await apiRequest(`/progress?user_id=${userId}`);
    }

    // -------------------- AI FUNCTIONS --------------------
    async function getAITutorResponse(query) {
        const data = await apiRequest('/ai/tutor', { method: 'POST', body: JSON.stringify({ query }) });
        return data.response;
    }

    async function generateContent(topic) {
        const data = await apiRequest('/ai/generate-content', { method: 'POST', body: JSON.stringify({ topic }) });
        return data.content;
    }

    // -------------------- FILE UPLOAD --------------------
    async function uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        try {
            const response = await fetch(`${API_BASE_URL}/upload-file`, { method: 'POST', body: formData });
            const data = await response.json();
            if (!response.ok) throw new Error(data.error || 'Upload failed');
            showAlert('File uploaded successfully!', 'success');
            return data;
        } catch (error) {
            throw error;
        }
    }

    // -------------------- VALIDATION --------------------
    function validateEmail(email) { return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email); }
    function validatePassword(password) { return password.length >= 8; }
    function validateRequired(value) { return value && value.trim().length > 0; }

    // -------------------- DOM READY --------------------
    function domReady(fn) {
        if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', fn);
        else fn();
    }

    // -------------------- TEACHER FUNCTIONS --------------------
    async function getTeacherDashboard() {
        return await apiRequest('/teacher/dashboard');
    }

    async function getTeacherClasses() {
        return await apiRequest('/teacher/classes');
    }

    async function getTeacherGrading() {
        return await apiRequest('/teacher/grading');
    }

    async function getTeacherLessons() {
        return await apiRequest('/teacher/lessons');
    }

    async function getTeacherQuizzes() {
        return await apiRequest('/teacher/quizzes');
    }

    async function getQuizResults(quizId) {
        return await apiRequest(`/teacher/quizzes/${quizId}/results`);
    }

    // -------------------- EXPORT --------------------
    window.EDUApp = {
        login, getMe, register, logout, checkRole,
        getLessons, getLesson, getQuizzes, getQuizAttempts,
        getStudentDashboard, updateProfile, updateProgress,
        markLessonAsViewed, getProgress, getAITutorResponse, generateContent, uploadFile,
        getTeacherDashboard, getTeacherClasses, getTeacherGrading, getTeacherLessons, getTeacherQuizzes, getQuizResults,
        showAlert, setLoading, validateEmail, validatePassword, validateRequired, domReady, apiRequest
    };
})();
