// FactoryRescue Authentication Handler
const Auth = {
    // Current user
    currentUser: null,

    // Initialize auth state
    init() {
        this.currentUser = Api.getUser();
        this.updateUI();
    },

    // Check if user is logged in
    isLoggedIn() {
        return !!Api.getToken() && !!this.currentUser;
    },

    // Get current user role
    getRole() {
        return this.currentUser ? this.currentUser.role : null;
    },

    // Login user
    async login(email, password) {
        try {
            const data = await Api.auth.login(email, password);
            
            // Store token and user
            Api.setToken(data.access_token);
            Api.setUser(data.user);
            this.currentUser = data.user;
            
            this.updateUI();
            this.showToast('Welcome back!', 'success');
            
            // Redirect to appropriate dashboard based on role
            this.redirectToDashboard(data.user.role);
            
            return { success: true };
        } catch (error) {
            this.showToast(error.message, 'error');
            return { success: false, error: error.message };
        }
    },

    // Register new user
    async register(userData) {
        try {
            const data = await Api.auth.register(userData);
            
            this.showToast('Account created successfully! Please login.', 'success');
            return { success: true };
        } catch (error) {
            this.showToast(error.message, 'error');
            return { success: false, error: error.message };
        }
    },

    // Logout user
    logout() {
        Api.removeToken();
        Api.removeUser();
        this.currentUser = null;
        
        this.updateUI();
        showPage('landing');
        this.showToast('Logged out successfully', 'success');
    },

    // Get role badge HTML
    getRoleBadge(role) {
        const badges = {
            'factory': '<span class="role-badge factory">🏭 Factory</span>',
            'workshop': '<span class="role-badge workshop">🔧 Workshop</span>',
            'admin': '<span class="role-badge admin">⚡ Admin</span>'
        };
        return badges[role] || '';
    },

    // Update UI based on auth state
    updateUI() {
        const navAuth = document.getElementById('navAuth');
        const navUser = document.getElementById('navUser');
        const userName = document.getElementById('userName');
        const navDashboardLink = document.getElementById('navDashboardLink');

        if (this.isLoggedIn()) {
            if (navAuth) navAuth.style.display = 'none';
            if (navUser) navUser.style.display = 'flex';
            
            // Update name with role badge
            if (userName) {
                const roleBadge = this.getRoleBadge(this.currentUser.role);
                userName.innerHTML = `${this.currentUser.name} ${roleBadge}`;
            }
            
            // Update dashboard link based on role
            if (navDashboardLink) {
                const role = this.currentUser.role;
                let dashboardPage = 'factory-dashboard';
                let dashboardLabel = 'Factory Dashboard';
                if (role === 'workshop') {
                    dashboardPage = 'workshop-dashboard';
                    dashboardLabel = 'Workshop Dashboard';
                } else if (role === 'admin') {
                    dashboardPage = 'admin';
                    dashboardLabel = 'Admin Panel';
                }
                
                navDashboardLink.setAttribute('onclick', `showPage('${dashboardPage}')`);
                navDashboardLink.textContent = dashboardLabel;
            }
        } else {
            if (navAuth) navAuth.style.display = 'flex';
            if (navUser) navUser.style.display = 'none';
        }
    },



    // Redirect to appropriate dashboard based on role
    redirectToDashboard(role) {
        switch(role) {
            case 'factory':
                showPage('factory-dashboard');
                break;
            case 'workshop':
                showPage('workshop-dashboard');
                break;
            case 'admin':
                showPage('admin');
                break;
            default:
                showPage('landing');
        }
    },

    // Show toast notification
    showToast(message, type = 'info') {
        if (typeof window.showToast === 'function') {
            window.showToast(message, type);
        } else {
            alert(message);
        }
    }
};

// Export for use in other files
window.Auth = Auth;

// Login form handler
document.addEventListener('DOMContentLoaded', () => {
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const email = document.getElementById('loginEmail').value;
            const password = document.getElementById('loginPassword').value;
            
            const btn = loginForm.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = 'Signing in...';
            
            const result = await Auth.login(email, password);
            
            btn.disabled = false;
            btn.textContent = 'Sign In';
        });
    }
});

// Register form handler
document.addEventListener('DOMContentLoaded', () => {
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const userData = {
                name: document.getElementById('registerName').value,
                email: document.getElementById('registerEmail').value,
                password: document.getElementById('registerPassword').value,
                role: document.getElementById('registerRole').value
            };
            
            if (!userData.role) {
                window.showToast('Please select your role', 'error');
                return;
            }
            
            const btn = registerForm.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = 'Creating account...';
            
            const result = await Auth.register(userData);
            
            btn.disabled = false;
            btn.textContent = 'Create Account';
            
            if (result.success) {
                registerForm.reset();
                setTimeout(() => showPage('login'), 1500);
            }
        });
    }
});
