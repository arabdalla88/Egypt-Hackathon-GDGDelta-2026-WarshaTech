// FactoryRescue API Client
const API_BASE_URL = 'https://warshatech-916158038811.us-central1.run.app/api';

const Api = {
    // Get auth token from localStorage
    getToken() {
        return localStorage.getItem('token');
    },

    // Set auth token
    setToken(token) {
        localStorage.setItem('token', token);
    },

    // Remove auth token
    removeToken() {
        localStorage.removeItem('token');
    },

    // Get user data from localStorage
    getUser() {
        const user = localStorage.getItem('user');
        return user ? JSON.parse(user) : null;
    },

    // Set user data
    setUser(user) {
        localStorage.setItem('user', JSON.stringify(user));
    },

    // Remove user data
    removeUser() {
        localStorage.removeItem('user');
    },

    // Make API request
    async request(endpoint, options = {}) {
        const token = this.getToken();
        
        const headers = {
            'Content-Type': 'application/json',
            ...(token && { 'Authorization': `Bearer ${token}` }),
            ...options.headers
        };

        try {
            const response = await fetch(`${API_BASE_URL}${endpoint}`, {
                ...options,
                headers
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.error || 'Request failed');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    // GET request
    async get(endpoint) {
        return this.request(endpoint, { method: 'GET' });
    },

    // POST request
    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    },

    // PUT request
    async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    },

    // DELETE request
    async delete(endpoint) {
        return this.request(endpoint, { method: 'DELETE' });
    },

    // ============ Auth Endpoints ============
    auth: {
        async register(data) {
            return Api.post('/auth/register', data);
        },

        async login(email, password) {
            return Api.post('/auth/login', { email, password });
        },

        async getMe() {
            return Api.get('/auth/me');
        },

        async changePassword(currentPassword, newPassword) {
            return Api.post('/auth/change-password', {
                current_password: currentPassword,
                new_password: newPassword
            });
        }
    },

    // ============ User Endpoints ============
    users: {
        async getAll(params = {}) {
            const query = new URLSearchParams(params).toString();
            return Api.get(`/users${query ? '?' + query : ''}`);
        },

        async getById(id) {
            return Api.get(`/users/${id}`);
        },

        async delete(id) {
            return Api.delete(`/users/${id}`);
        },

        async getStats() {
            return Api.get('/users/stats');
        }
    },

    // ============ Workshop Endpoints ============
    workshops: {
        async getAll(params = {}) {
            const query = new URLSearchParams(params).toString();
            return Api.get(`/workshops${query ? '?' + query : ''}`);
        },

        async getById(id) {
            return Api.get(`/workshops/${id}`);
        },

        async getProfile() {
            return Api.get('/workshops/profile');
        },

        async updateProfile(data) {
            return Api.put('/workshops/profile', data);
        },

        async search(material, machine) {
            const params = new URLSearchParams();
            if (material) params.append('material', material);
            if (machine) params.append('machine', machine);
            return Api.get(`/workshops/search?${params.toString()}`);
        }
    },

    // ============ Request Endpoints ============
    requests: {
        async create(data) {
            return Api.post('/requests', data);
        },

        async getAll(params = {}) {
            const query = new URLSearchParams(params).toString();
            return Api.get(`/requests${query ? '?' + query : ''}`);
        },

        async getById(id) {
            return Api.get(`/requests/${id}`);
        },

        async update(id, data) {
            return Api.put(`/requests/${id}`, data);
        },

        async updateStatus(id, status) {
            return Api.put(`/requests/${id}/status`, { status });
        },

        async delete(id) {
            return Api.delete(`/requests/${id}`);
        },

        async selectWorkshop(requestId, workshopId) {
            return Api.post(`/requests/${requestId}/select-workshop`, { workshop_id: workshopId });
        }
    },


    // ============ Match Endpoints ============
    matches: {
        async generate(requestId) {
            return Api.post(`/matches/request/${requestId}`);
        },

        async getForRequest(requestId) {
            return Api.get(`/matches/request/${requestId}`);
        },

        async respond(matchId, action, deliveryTime = null) {
            const data = { action };
            if (deliveryTime) data.delivery_time = deliveryTime;
            return Api.post(`/matches/${matchId}/respond`, data);
        },

        async getForWorkshop(workshopId, status) {
            const params = new URLSearchParams();
            if (status) params.append('status', status);
            return Api.get(`/matches/workshop/${workshopId}?${params.toString()}`);
        }
    }

};

// Export for use in other files
window.Api = Api;
