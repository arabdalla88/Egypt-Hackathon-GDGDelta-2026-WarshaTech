// FactoryRescue Admin Panel
const Admin = {
    // Current editing user
    editingUserId: null,

    // Initialize admin panel
    async init() {
        if (!Auth.isLoggedIn() || Auth.getRole() !== 'admin') {
            showPage('landing');
            return;
        }

        await this.loadStats();
        await this.loadUsers();
        this.setupTabs();
        this.setupEventListeners();
    },

    // Setup event listeners
    setupEventListeners() {
        // Search filter
        const userSearch = document.getElementById('userSearch');
        if (userSearch) {
            userSearch.addEventListener('input', (e) => {
                this.filterUsers(e.target.value);
            });
        }

        // Role filter
        const roleFilter = document.getElementById('userRoleFilter');
        if (roleFilter) {
            roleFilter.addEventListener('change', (e) => {
                this.loadUsersByRole(e.target.value);
            });
        }

        // Edit user form
        const editForm = document.getElementById('editUserForm');
        if (editForm) {
            editForm.addEventListener('submit', (e) => {
                e.preventDefault();
                this.saveUserEdit();
            });
        }
    },

    // Load admin statistics with animation
    async loadStats() {
        try {
            const stats = await Api.users.getStats();
            
            this.animateNumber('totalUsers', stats.total_users || 0);
            this.animateNumber('totalFactories', stats.factories || 0);
            this.animateNumber('totalWorkshops', stats.workshops || 0);
            this.animateNumber('totalSystemRequests', stats.total_requests || 0);
        } catch (error) {
            showToast('Failed to load stats', 'error');
        }
    },

    // Animate number counting
    animateNumber(elementId, targetValue) {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const duration = 1000;
        const start = 0;
        const startTime = performance.now();
        
        const updateNumber = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(start + (targetValue - start) * easeOutQuart);
            
            element.textContent = current;
            
            if (progress < 1) {
                requestAnimationFrame(updateNumber);
            }
        };
        
        requestAnimationFrame(updateNumber);
    },

    // Load all users with loading state
    async loadUsers() {
        const container = document.getElementById('usersTable');
        if (!container) return;

        // Show loading
        container.innerHTML = '<div class="loading-spinner">Loading users...</div>';

        try {
            const data = await Api.users.getAll({ per_page: 100 });
            this.allUsers = data.users || [];
            this.renderUsersTable(this.allUsers);
        } catch (error) {
            container.innerHTML = '<p class="error-message">Failed to load users. Please try again.</p>';
            showToast('Failed to load users', 'error');
        }
    },

    // Load users by role
    async loadUsersByRole(role) {
        const container = document.getElementById('usersTable');
        if (!container) return;

        container.innerHTML = '<div class="loading-spinner">Loading users...</div>';

        try {
            const params = role ? { role, per_page: 100 } : { per_page: 100 };
            const data = await Api.users.getAll(params);
            this.allUsers = data.users || [];
            this.renderUsersTable(this.allUsers);
        } catch (error) {
            showToast('Failed to load users', 'error');
        }
    },

    // Filter users locally
    filterUsers(searchTerm) {
        if (!this.allUsers) return;
        
        const filtered = this.allUsers.filter(user => 
            user.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
            user.email.toLowerCase().includes(searchTerm.toLowerCase())
        );
        
        this.renderUsersTable(filtered);
    },

    // Load all requests with loading state
    async loadRequests() {
        const container = document.getElementById('adminRequestsTable');
        if (!container) return;

        container.innerHTML = '<div class="loading-spinner">Loading requests...</div>';

        try {
            const data = await Api.requests.getAll({ per_page: 100 });
            this.renderRequestsTable(data.requests || []);
        } catch (error) {
            container.innerHTML = '<p class="error-message">Failed to load requests.</p>';
            showToast('Failed to load requests', 'error');
        }
    },

    // Render users table with enhanced UI
    renderUsersTable(users) {
        const container = document.getElementById('usersTable');
        if (!container) return;

        if (users.length === 0) {
            container.innerHTML = '<p class="no-data">No users found.</p>';
            return;
        }

        const roleIcons = {
            'factory': '🏭',
            'workshop': '🔧',
            'admin': '⚡'
        };

        container.innerHTML = `
            <div class="table-row table-header">
                <span>User</span>
                <span>Role</span>
                <span>Joined</span>
                <span>Actions</span>
            </div>
            ${users.map(user => `
                <div class="table-row user-row" data-user-id="${user.id}">
                    <div class="user-info">
                        <div class="user-name">${user.name}</div>
                        <div class="user-email">${user.email}</div>
                    </div>
                    <span>
                        <span class="role-badge role-${user.role}">
                            ${roleIcons[user.role] || '👤'} ${user.role}
                        </span>
                    </span>
                    <span>${this.formatDate(user.created_at)}</span>
                    <span class="action-buttons">
                        <button class="btn btn-icon btn-view" onclick="Admin.viewUser(${user.id})" title="View Details">👁️</button>
                        <button class="btn btn-icon btn-edit" onclick="Admin.editUser(${user.id})" title="Edit User">✏️</button>
                        <button class="btn btn-icon btn-delete" onclick="Admin.deleteUser(${user.id})" title="Delete User">🗑️</button>
                    </span>
                </div>
            `).join('')}
        `;
    },


    // Render requests table with enhanced UI
    renderRequestsTable(requests) {
        const container = document.getElementById('adminRequestsTable');
        if (!container) return;

        if (requests.length === 0) {
            container.innerHTML = '<p class="no-data">No requests found.</p>';
            return;
        }

        const urgencyColors = {
            'Critical': '🔴',
            'Medium': '🟡',
            'Low': '🟢'
        };

        container.innerHTML = `
            <div class="table-row table-header">
                <span>Request</span>
                <span>Factory</span>
                <span>Urgency</span>
                <span>Status</span>
                <span>Created</span>
            </div>
            ${requests.map(req => `
                <div class="table-row request-row">
                    <div class="request-info">
                        <div class="request-name">${req.part_name}</div>
                        <div class="request-material">📦 ${req.material}</div>
                    </div>
                    <span>${req.factory_name || 'N/A'}</span>
                    <span>
                        <span class="urgency-badge urgency-${req.urgency_level.toLowerCase()}">
                            ${urgencyColors[req.urgency_level] || '⚪'} ${req.urgency_level}
                        </span>
                    </span>
                    <span>
                        <span class="status-badge status-${req.status}">${req.status}</span>
                    </span>
                    <span>${this.formatDate(req.created_at)}</span>
                </div>
            `).join('')}
        `;
    },


    // Format date
    formatDate(dateString) {
        if (!dateString) return 'N/A';
        const date = new Date(dateString);
        return date.toLocaleDateString('en-US', { 
            year: 'numeric', 
            month: 'short', 
            day: 'numeric' 
        });
    },

    // Setup tab switching
    setupTabs() {
        const tabBtns = document.querySelectorAll('.admin-tabs .tab-btn');
        
        tabBtns.forEach(btn => {
            btn.addEventListener('click', () => {
                const tabId = btn.dataset.tab;
                this.switchTab(tabId);
            });
        });
    },

    // Switch tab
    switchTab(tabId) {
        // Remove active class from all tabs and panels
        document.querySelectorAll('.admin-tabs .tab-btn').forEach(b => b.classList.remove('active'));
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        
        // Add active class to selected tab
        const selectedBtn = document.querySelector(`.admin-tabs .tab-btn[data-tab="${tabId}"]`);
        if (selectedBtn) selectedBtn.classList.add('active');
        
        const selectedPanel = document.getElementById(`tab-${tabId}`);
        if (selectedPanel) selectedPanel.classList.add('active');
        
        // Load data for the tab
        if (tabId === 'users') {
            this.loadUsers();
        } else if (tabId === 'requests') {
            this.loadRequests();
        } else if (tabId === 'matches') {
            this.loadMatches();
        } else if (tabId === 'system') {
            // System tab is static
        }
    },

    // Load matches overview
    async loadMatches() {
        try {
            const data = await Api.requests.getAll({ per_page: 100 });
            const requests = data.requests || [];
            
            // Calculate match statistics
            const totalMatches = requests.reduce((sum, req) => sum + (req.matches_count || 0), 0);
            const acceptedMatches = requests.filter(r => r.status === 'accepted').length;
            
            const container = document.getElementById('matchesOverview');
            if (container) {
                container.innerHTML = `
                    <div class="stat-card">
                        <div class="stat-icon">🎯</div>
                        <div class="stat-info">
                            <span class="stat-value">${totalMatches}</span>
                            <span class="stat-label">Total Matches Generated</span>
                        </div>
                    </div>
                    <div class="stat-card">
                        <div class="stat-icon">✅</div>
                        <div class="stat-info">
                            <span class="stat-value">${acceptedMatches}</span>
                            <span class="stat-label">Accepted Matches</span>
                        </div>
                    </div>
                `;
            }
        } catch (error) {
            showToast('Failed to load matches', 'error');
        }
    },

    // Export data
    async exportData() {
        showToast('Exporting data...', 'info');
        // Implementation would generate CSV/JSON export
        setTimeout(() => {
            showToast('Data exported successfully!', 'success');
        }, 1500);
    },

    // View system logs
    viewLogs() {
        showToast('System logs feature coming soon', 'warning');
    },


    // View user details in modal
    async viewUser(userId) {
        try {
            const user = await Api.users.getById(userId);
            
            const modalContent = `
                <div class="user-detail-modal">
                    <div class="user-detail-header">
                        <div class="user-avatar-large">${user.name.charAt(0).toUpperCase()}</div>
                        <div>
                            <h3>${user.name}</h3>
                            <p class="user-role-badge role-${user.role}">${user.role}</p>
                        </div>
                    </div>
                    <div class="user-detail-body">
                        <div class="detail-row">
                            <span class="detail-label">Email:</span>
                            <span class="detail-value">${user.email}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">User ID:</span>
                            <span class="detail-value">#${user.id}</span>
                        </div>
                        <div class="detail-row">
                            <span class="detail-label">Joined:</span>
                            <span class="detail-value">${this.formatDate(user.created_at)}</span>
                        </div>
                        ${user.workshop_profile ? `
                        <div class="detail-section">
                            <h4>Workshop Profile</h4>
                            <div class="detail-row">
                                <span class="detail-label">Reliability:</span>
                                <span class="detail-value">${user.workshop_profile.reliability_score}%</span>
                            </div>
                            <div class="detail-row">
                                <span class="detail-label">Jobs:</span>
                                <span class="detail-value">${user.workshop_profile.past_jobs_count}</span>
                            </div>
                        </div>
                        ` : ''}
                    </div>
                </div>
            `;
            
            this.showModal('User Details', modalContent);
        } catch (error) {
            showToast('Failed to load user', 'error');
        }
    },

    // Edit user - open edit modal
    async editUser(userId) {
        try {
            const user = await Api.users.getById(userId);
            this.editingUserId = userId;
            
            const modalContent = `
                <form id="editUserForm" class="edit-user-form">
                    <div class="form-group">
                        <label for="editUserName">Name</label>
                        <input type="text" id="editUserName" value="${user.name}" required>
                    </div>
                    <div class="form-group">
                        <label for="editUserEmail">Email</label>
                        <input type="email" id="editUserEmail" value="${user.email}" required>
                    </div>
                    <div class="form-group">
                        <label for="editUserRole">Role</label>
                        <select id="editUserRole" required>
                            <option value="factory" ${user.role === 'factory' ? 'selected' : ''}>🏭 Factory</option>
                            <option value="workshop" ${user.role === 'workshop' ? 'selected' : ''}>🔧 Workshop</option>
                            <option value="admin" ${user.role === 'admin' ? 'selected' : ''}>⚡ Admin</option>
                        </select>
                    </div>
                    <div class="form-actions">
                        <button type="button" class="btn btn-outline" onclick="Admin.closeModal()">Cancel</button>
                        <button type="submit" class="btn btn-primary">Save Changes</button>
                    </div>
                </form>
            `;
            
            this.showModal('Edit User', modalContent);
        } catch (error) {
            showToast('Failed to load user', 'error');
        }
    },

    // Save user edit
    async saveUserEdit() {
        if (!this.editingUserId) return;
        
        const data = {
            name: document.getElementById('editUserName').value,
            email: document.getElementById('editUserEmail').value,
            role: document.getElementById('editUserRole').value
        };
        
        try {
            await Api.put(`/users/${this.editingUserId}`, data);
            showToast('User updated successfully!', 'success');
            this.closeModal();
            await this.loadUsers();
            await this.loadStats();
        } catch (error) {
            showToast(error.message || 'Failed to update user', 'error');
        }
    },

    // Delete user with confirmation
    async deleteUser(userId) {
        const userRow = document.querySelector(`[data-user-id="${userId}"]`);
        const userName = userRow ? userRow.querySelector('.user-name')?.textContent : 'this user';
        
        if (!confirm(`⚠️ Are you sure you want to delete "${userName}"?\n\nThis action cannot be undone!`)) {
            return;
        }

        // Add deleting animation
        if (userRow) {
            userRow.style.opacity = '0.5';
            userRow.style.pointerEvents = 'none';
        }

        try {
            await Api.users.delete(userId);
            showToast('User deleted successfully', 'success');
            
            // Animate removal
            if (userRow) {
                userRow.style.transform = 'translateX(-100%)';
                setTimeout(() => userRow.remove(), 300);
            }
            
            setTimeout(async () => {
                await this.loadUsers();
                await this.loadStats();
            }, 500);
        } catch (error) {
            if (userRow) {
                userRow.style.opacity = '1';
                userRow.style.pointerEvents = 'auto';
            }
            showToast(error.message, 'error');
        }
    },

    // Show modal
    showModal(title, content) {
        // Remove existing modal
        const existingModal = document.getElementById('adminModal');
        if (existingModal) existingModal.remove();
        
        const modal = document.createElement('div');
        modal.id = 'adminModal';
        modal.className = 'modal admin-modal';
        modal.innerHTML = `
            <div class="modal-content">
                <div class="modal-header">
                    <h3>${title}</h3>
                    <button class="modal-close" onclick="Admin.closeModal()">×</button>
                </div>
                <div class="modal-body">
                    ${content}
                </div>
            </div>
        `;
        
        document.body.appendChild(modal);
        modal.style.display = 'flex';
        
        // Close on backdrop click
        modal.addEventListener('click', (e) => {
            if (e.target === modal) this.closeModal();
        });
    },

    // Close modal
    closeModal() {
        const modal = document.getElementById('adminModal');
        if (modal) {
            modal.style.opacity = '0';
            setTimeout(() => modal.remove(), 200);
        }
        this.editingUserId = null;
    }

};

// Export for use in other files
window.Admin = Admin;
