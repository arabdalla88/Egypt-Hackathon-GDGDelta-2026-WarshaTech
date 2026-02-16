// FactoryRescue Main Application
// This is the main entry point that ties everything together

// Global app state
const App = {
    currentPage: 'landing',
    
    // Initialize the application
    init() {
        console.log('Initializing FactoryRescue App...');
        
        // Initialize auth
        Auth.init();
        
        // Setup global event listeners
        this.setupEventListeners();
        
        // Check for existing session and redirect to appropriate dashboard
        if (Auth.isLoggedIn()) {
            this.handlePostLogin();
        } else {
            // Show landing page only if not logged in
            showPage('landing');
        }

        
        console.log('FactoryRescue App initialized!');
    },
    
    // Setup global event listeners
    setupEventListeners() {
        // Close modals on escape key
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                closeMatchModal();
                closeRequestModal();
            }
        });
        
        // Close modals on backdrop click
        document.addEventListener('click', (e) => {
            if (e.target.classList.contains('modal')) {
                closeMatchModal();
                closeRequestModal();
            }
        });
    },
    
    // Handle post-login routing
    handlePostLogin() {
        const role = Auth.getRole();
        
        if (role === 'factory') {
            showPage('factory-dashboard');
        } else if (role === 'workshop') {
            showPage('workshop-dashboard');
        } else if (role === 'admin') {
            showPage('admin');
        }
    }
};

// ============ Navigation Functions ============

// Show a specific page
function showPage(pageName) {
    // Close mobile menu when navigating
    closeMobileMenu();
    
    // Hide all pages

    document.querySelectorAll('.page').forEach(page => {
        page.style.display = 'none';
    });
    
    // Show the requested page
    const targetPage = document.getElementById(`page-${pageName}`);
    if (targetPage) {
        targetPage.style.display = 'block';
        
        // Scroll to top
        window.scrollTo(0, 0);
        
        // Update nav links
        document.querySelectorAll('.nav-link').forEach(link => {
            link.classList.remove('active');
            if (link.dataset.page === pageName) {
                link.classList.add('active');
            }
        });
        
        // Initialize page-specific functionality
        initializePage(pageName);
    }
}

// Initialize page-specific functionality
function initializePage(pageName) {
    switch (pageName) {
        case 'landing':
            // Landing page already initialized
            break;
            
        case 'workshops':
            if (window.Landing) {
                Landing.loadWorkshops();
            }
            break;
            
        case 'factory-dashboard':
            if (window.Dashboard) {
                Dashboard.init();
            }
            break;
            
        case 'workshop-dashboard':
            if (window.Dashboard) {
                Dashboard.init();
            }
            break;
            
        case 'admin':
            if (window.Admin) {
                Admin.init();
            }
            break;
    }
}

// Toggle mobile menu
function toggleMobileMenu() {
    const navLinks = document.getElementById('navLinks');
    const menuBtn = document.querySelector('.mobile-menu-btn');
    
    if (navLinks.classList.contains('active')) {
        navLinks.classList.remove('active');
        menuBtn.classList.remove('active');
        // Remove overlay if exists
        const overlay = document.querySelector('.mobile-menu-overlay');
        if (overlay) overlay.remove();
    } else {
        navLinks.classList.add('active');
        menuBtn.classList.add('active');
        // Create and add overlay
        const overlay = document.createElement('div');
        overlay.className = 'mobile-menu-overlay active';
        overlay.onclick = toggleMobileMenu;
        document.body.appendChild(overlay);
    }
}

// Close mobile menu (can be called from other functions)
function closeMobileMenu() {
    const navLinks = document.getElementById('navLinks');
    const menuBtn = document.querySelector('.mobile-menu-btn');
    
    navLinks.classList.remove('active');
    menuBtn.classList.remove('active');
    
    const overlay = document.querySelector('.mobile-menu-overlay');
    if (overlay) overlay.remove();
}

// Logout function
function logout() {
    Auth.logout();
}

// ============ Modal Functions ============

// Show new request modal
function showNewRequestModal() {
    if (!Auth.isLoggedIn()) {
        showPage('login');
        showToast('Please login to create a request', 'warning');
        return;
    }
    
    if (Auth.getRole() !== 'factory') {
        showToast('Only factories can create requests', 'error');
        return;
    }
    
    const modal = document.getElementById('requestModal');
    if (modal) {
        modal.style.display = 'flex';
    }
}

// Close request modal
function closeRequestModal() {
    const modal = document.getElementById('requestModal');
    if (modal) {
        modal.style.display = 'none';
    }
    
    // Reset form
    const form = document.getElementById('requestForm');
    if (form) {
        form.reset();
    }
}

// Close match modal
function closeMatchModal() {
    const modal = document.getElementById('matchModal');
    if (modal) {
        modal.style.display = 'none';
    }
}

// ============ Toast Notifications ============

// Show toast notification
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = {
        success: '✓',
        error: '✕',
        warning: '⚠',
        info: 'ℹ'
    };
    
    toast.innerHTML = `
        <span class="toast-icon">${icons[type] || icons.info}</span>
        <span class="toast-message">${message}</span>
        <button class="toast-close" onclick="this.parentElement.remove()">×</button>
    `;
    
    container.appendChild(toast);
    
    // Auto remove after 5 seconds
    setTimeout(() => {
        toast.remove();
    }, 5000);
}

// Make showToast available globally
window.showToast = showToast;

// ============ Navigation Functions ============

// Make showPage available globally
window.showPage = showPage;

// Make logout available globally
window.logout = logout;

// Make modal functions available globally
window.showNewRequestModal = showNewRequestModal;
window.closeRequestModal = closeRequestModal;
window.closeMatchModal = closeMatchModal;

// Make toggleMobileMenu available globally
window.toggleMobileMenu = toggleMobileMenu;

// Make Dashboard functions available globally for onclick handlers
window.Dashboard = Dashboard;

// ============ Initialize App ============

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    App.init();
});

// Make App available globally
window.App = App;
