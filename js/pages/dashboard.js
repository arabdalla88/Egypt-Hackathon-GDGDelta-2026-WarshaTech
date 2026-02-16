// FactoryRescue Dashboard
const Dashboard = {
    // Current dashboard type
    type: null,

    // Initialize dashboard
    async init() {
        if (!Auth.isLoggedIn()) {
            showPage('login');
            return;
        }

        const role = Auth.getRole();
        
        if (role === 'factory') {
            this.type = 'factory';
            await this.loadFactoryDashboard();
        } else if (role === 'workshop') {
            this.type = 'workshop';
            await this.loadWorkshopDashboard();
        } else if (role === 'admin') {
            showPage('admin');
        } else {
            showPage('landing');
        }
    },

    // Load factory dashboard
    async loadFactoryDashboard() {
        try {
            // Load requests
            const requestsData = await Api.requests.getAll();
            const requests = requestsData.requests || [];
            
            // Update stats
            document.getElementById('totalRequests').textContent = requestsData.total || 0;
            document.getElementById('pendingRequests').textContent = requests.filter(r => r.status === 'pending' || r.status === 'selecting').length;
            document.getElementById('matchedRequests').textContent = requests.filter(r => r.status === 'waiting_response').length;
            document.getElementById('completedRequests').textContent = requests.filter(r => r.status === 'accepted' || r.status === 'completed').length;
            
            // Render requests list
            this.renderRequestsList(requests);
        } catch (error) {
            showToast('Failed to load dashboard', 'error');
        }
    },

    // Load workshop dashboard
    async loadWorkshopDashboard() {
        try {
            // Load profile
            const profileData = await Api.workshops.getProfile();
            const profile = profileData;
            
            // Update stats
            document.getElementById('workshopReliability').textContent = profile.reliability_score || 0;
            document.getElementById('workshopJobs').textContent = profile.past_jobs_count || 0;
            document.getElementById('workshopDelivery').textContent = profile.avg_delivery_time || 0;
            
            // Helper function to format array or string to comma-separated string
            const formatArrayOrString = (value) => {
                if (!value) return '';
                if (Array.isArray(value)) return value.join(', ');
                if (typeof value === 'string') return value;
                return '';
            };
            
            // Populate profile form - handle both arrays and strings
            document.getElementById('machinesInput').value = formatArrayOrString(profile.machines_available);
            document.getElementById('precisionInput').value = profile.max_precision || '';
            document.getElementById('materialsInput').value = formatArrayOrString(profile.supported_materials);
            document.getElementById('deliveryTimeInput').value = profile.avg_delivery_time || '';
            
            // Load incoming requests (requests where this workshop was selected)
            const requestsData = await Api.requests.getAll();
            this.renderIncomingRequests(requestsData.requests || []);
            
            // Setup profile form handler
            this.setupProfileForm();
        } catch (error) {
            console.error('Dashboard load error:', error);
            showToast('Failed to load dashboard: ' + (error.message || 'Unknown error'), 'error');
        }
    },


    // Render requests list for factory
    renderRequestsList(requests) {
        const container = document.getElementById('requestsList');
        if (!container) return;

        if (requests.length === 0) {
            container.innerHTML = '<p class="no-requests">No requests yet. Create your first request!</p>';
            return;
        }

        container.innerHTML = requests.map(req => this.renderFactoryRequestCard(req)).join('');
    },

    // Render single factory request card
    renderFactoryRequestCard(req) {
        let actionButton = '';
        let statusBadge = `<span class="status-badge status-${req.status}">${this.translateStatus(req.status)}</span>`;
        
        if (req.status === 'selecting') {
            actionButton = `<button class="btn btn-primary btn-sm" onclick="Dashboard.showWorkshopSelection('${req.id}')">Select Workshop</button>`;

        } else if (req.status === 'waiting_response') {
            actionButton = `<span class="waiting-text">⏳ Waiting for workshop response...</span>`;
        } else if (req.status === 'accepted') {
            actionButton = `<span class="accepted-text">✅ Accepted - Delivery: ${req.final_delivery_time} hrs</span>`;
        }

        return `
            <div class="request-card" data-id="${req.id}">
                <div class="request-info">
                    <div class="request-name">${req.part_name}</div>
                    <div class="request-meta">
                        <span>📦 ${req.material}</span>
                        <span>📏 ${req.tolerance || 'N/A'}</span>
                        <span>🔢 Qty: ${req.quantity}</span>
                        <span>⏰ ${this.formatUrgency(req.urgency_level)}</span>
                    </div>
                    ${req.selected_workshop_name ? `<div class="selected-workshop">🏭 Selected: ${req.selected_workshop_name}</div>` : ''}
                </div>
                <div class="request-actions">
                    ${statusBadge}
                    ${actionButton}
                </div>
            </div>
        `;
    },

    // Translate status to Arabic/English
    translateStatus(status) {
        const translations = {
            'pending': 'Pending',
            'selecting': 'Select Workshop',
            'waiting_response': 'Waiting Response',
            'accepted': 'Accepted',
            'rejected': 'Rejected',
            'completed': 'Completed'
        };
        return translations[status] || status;
    },

    // Render incoming requests for workshop
    renderIncomingRequests(requests) {
        const container = document.getElementById('incomingList');
        if (!container) return;

        if (requests.length === 0) {
            container.innerHTML = '<p class="no-requests">No incoming requests yet.</p>';
            return;
        }

        container.innerHTML = requests.map(req => {
            let actionButtons = '';
            
            if (req.status === 'waiting_response') {
                actionButtons = `
                    <div class="response-form">
                        <input type="number" id="deliveryTime_${req.id}" placeholder="Delivery time (hrs)" min="1" class="delivery-input">
                        <button class="btn btn-primary btn-sm" onclick="Dashboard.respondToRequest('${req.id}', 'accept')">Accept</button>
                        <button class="btn btn-outline btn-sm" onclick="Dashboard.respondToRequest('${req.id}', 'reject')">Reject</button>
                    </div>
                `;

            } else if (req.status === 'accepted') {
                actionButtons = `<span class="status-badge status-accepted">✅ Accepted - Delivery: ${req.final_delivery_time} hrs</span>`;
            }

            return `
                <div class="request-card" data-id="${req.id}">
                    <div class="request-info">
                        <div class="request-name">${req.part_name}</div>
                        <div class="request-meta">
                            <span>🏭 ${req.factory_name || 'Factory'}</span>
                            <span>📦 ${req.material}</span>
                            <span>📏 ${req.tolerance || 'N/A'}</span>
                            <span>🔢 Qty: ${req.quantity}</span>
                            <span>⏰ ${this.formatUrgency(req.urgency_level)}</span>
                        </div>
                    </div>
                    <div class="request-actions">
                        <span class="status-badge status-${req.status}">${this.translateStatus(req.status)}</span>
                        ${actionButtons}
                    </div>
                </div>
            `;
        }).join('');
    },

    // Show workshop selection modal
    async showWorkshopSelection(requestId) {
        console.log('Opening workshop selection for request:', requestId);
        
        const modal = document.getElementById('matchModal');
        const modalBody = document.getElementById('matchResults');
        
        if (!modal || !modalBody) {
            console.error('Modal elements not found:', { modal, modalBody });
            showToast('Modal not found. Please refresh the page.', 'error');
            return;
        }

        try {
            showToast('Loading workshops...', 'info');
            
            // Get request details with matches
            const data = await Api.requests.getById(requestId);
            console.log('Request data received:', data);
            
            const matches = data.matches || [];
            console.log('Matches found:', matches.length);
            
            if (matches.length === 0) {
                modalBody.innerHTML = '<p class="no-matches">No matching workshops found. Try updating your request specifications.</p>';
            } else {
                modalBody.innerHTML = `
                    <div class="selection-header">
                        <h3>Select a Workshop</h3>
                        <p>Choose the best workshop for your part request</p>
                    </div>
                    <div class="workshops-selection-list">
                        ${matches.map(match => this.renderWorkshopSelectionCard(match, requestId)).join('')}
                    </div>
                `;
            }
            
            modal.style.display = 'flex';
        } catch (error) {
            console.error('Error loading workshops:', error);
            showToast('Failed to load workshops: ' + (error.message || 'Unknown error'), 'error');
            modalBody.innerHTML = '<p class="error">Failed to load workshops. Please try again.</p>';
        }
    },


    // Render workshop selection card
    renderWorkshopSelectionCard(match, requestId) {
        const scoreClass = match.compatibility_score >= 80 ? 'score-high' : 
                          match.compatibility_score >= 60 ? 'score-medium' : 'score-low';
        
        return `
            <div class="workshop-selection-card ${match.recommended ? 'recommended' : ''}" data-match-id="${match.id}">
                <div class="selection-header-row">
                    <div class="score-circle ${scoreClass}">
                        ${Math.round(match.compatibility_score)}
                    </div>
                    <div class="workshop-info">
                        <div class="workshop-name">${match.workshop_name || 'Workshop'}</div>
                        ${match.recommended ? '<span class="recommended-badge">⭐ Recommended</span>' : ''}
                    </div>
                    <button class="btn btn-primary" onclick="Dashboard.selectWorkshop('${requestId}', '${match.workshop_id}')">

                        Select This Workshop
                    </button>
                </div>
                <div class="match-details-grid">
                    <div class="detail-item">
                        <span class="label">Estimated Price</span>
                        <span class="value">$${match.estimated_price || 'N/A'}</span>
                    </div>
                    <div class="detail-item">
                        <span class="label">Est. Delivery</span>
                        <span class="value">${match.estimated_delivery_time || 'N/A'} hrs</span>
                    </div>
                    <div class="detail-item">
                        <span class="label">Precision Match</span>
                        <span class="value">${Math.round(match.precision_score)}%</span>
                    </div>
                    <div class="detail-item">
                        <span class="label">Material Match</span>
                        <span class="value">${Math.round(match.material_score)}%</span>
                    </div>
                </div>
            </div>
        `;
    },

    // Select workshop for request
    async selectWorkshop(requestId, workshopId) {
        try {
            showToast('Selecting workshop...', 'info');
            
            await Api.requests.selectWorkshop(requestId, workshopId);
            
            showToast('Workshop selected! Waiting for their response.', 'success');
            
            // Close modal and refresh
            closeMatchModal();
            await this.loadFactoryDashboard();
        } catch (error) {
            showToast(error.message, 'error');
        }
    },

    // Workshop responds to request
    async respondToRequest(requestId, action) {
        console.log('Responding to request:', requestId, 'action:', action);
        
        try {
            let deliveryTime = null;
            
            if (action === 'accept') {
                const deliveryInput = document.getElementById(`deliveryTime_${requestId}`);
                console.log('Delivery input element:', deliveryInput);
                
                if (!deliveryInput) {
                    showToast('Delivery time input not found', 'error');
                    return;
                }
                
                deliveryTime = deliveryInput.value;
                console.log('Delivery time value:', deliveryTime);
                
                if (!deliveryTime || deliveryTime < 1) {
                    showToast('Please enter a valid delivery time', 'error');
                    return;
                }
            }
            
            showToast(`${action === 'accept' ? 'Accepting' : 'Rejecting'} request...`, 'info');
            
            // Get the match for this request and workshop
            console.log('Fetching matches for request:', requestId);
            const matchesData = await Api.matches.getForRequest(requestId);
            console.log('Matches data:', matchesData);
            
            const match = matchesData.matches.find(m => m.status === 'pending');
            console.log('Found pending match:', match);
            
            if (!match) {
                showToast('No pending match found', 'error');
                return;
            }
            
            console.log('Sending respond API call:', { matchId: match.id, action, deliveryTime });
            await Api.matches.respond(match.id, action, deliveryTime);
            
            showToast(`Request ${action}ed successfully!`, 'success');
            
            // Reload dashboard
            await this.loadWorkshopDashboard();
        } catch (error) {
            console.error('Error in respondToRequest:', error);
            showToast(error.message || 'Failed to respond to request', 'error');
        }
    },


    // Format urgency level
    formatUrgency(level) {
        const colors = {
            'Critical': '🔴 Critical',
            'Medium': '🟡 Medium',
            'Low': '🟢 Low'
        };
        return colors[level] || level;
    },

    // Setup profile form handler
    setupProfileForm() {
        const form = document.getElementById('profileForm');
        if (!form) return;

        form.addEventListener('submit', async (e) => {
            e.preventDefault();

            const data = {
                machines_available: document.getElementById('machinesInput').value.split(',').map(s => s.trim()).filter(s => s),
                max_precision: document.getElementById('precisionInput').value,
                supported_materials: document.getElementById('materialsInput').value.split(',').map(s => s.trim()).filter(s => s),
                avg_delivery_time: parseInt(document.getElementById('deliveryTimeInput').value) || 0
            };

            try {
                await Api.workshops.updateProfile(data);
                showToast('Profile updated successfully!', 'success');
            } catch (error) {
                showToast(error.message, 'error');
            }
        });
    },

    // Create new request
    async createRequest(requestData) {
        try {
            const data = await Api.requests.create(requestData);
            showToast('Request created! Please select a workshop.', 'success');
            
            // Close modal and show workshop selection
            closeRequestModal();
            
            // Show workshop selection modal immediately
            this.showWorkshopSelection(data.request.id);
            
            return { success: true };
        } catch (error) {
            showToast(error.message, 'error');
            return { success: false, error: error.message };
        }
    },

    // Filter requests by status
    async filterRequests(filter, clickedBtn) {
        // Update active tab
        document.querySelectorAll('.requests-section .tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        if (clickedBtn) clickedBtn.classList.add('active');

        try {
            const requestsData = await Api.requests.getAll();
            let requests = requestsData.requests || [];
            
            // Filter by status
            if (filter !== 'all') {
                requests = requests.filter(r => r.status === filter);
            }
            
            this.renderRequestsList(requests);
        } catch (error) {
            showToast('Failed to filter requests', 'error');
        }
    },

    // Filter incoming requests
    async filterIncoming(filter, clickedBtn) {
        // Update active tab
        document.querySelectorAll('.incoming-section .tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        if (clickedBtn) clickedBtn.classList.add('active');

        try {
            const requestsData = await Api.requests.getAll();
            let requests = requestsData.requests || [];
            
            // Filter by status
            if (filter !== 'all') {
                requests = requests.filter(r => r.status === filter);
            }
            
            this.renderIncomingRequests(requests);
        } catch (error) {
            showToast('Failed to filter requests', 'error');
        }
    }
};

// Export for use in other files
window.Dashboard = Dashboard;

// Request form handler
document.addEventListener('DOMContentLoaded', () => {
    const requestForm = document.getElementById('requestForm');
    if (requestForm) {
        requestForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const requestData = {
                part_name: document.getElementById('partName').value,
                material: document.getElementById('partMaterial').value,
                tolerance: document.getElementById('partTolerance').value || null,
                quantity: parseInt(document.getElementById('partQuantity').value) || 1,
                urgency_level: document.getElementById('partUrgency').value,
                description: document.getElementById('partDescription').value || null
            };
            
            if (Auth.getRole() === 'factory') {
                await Dashboard.createRequest(requestData);
            } else {
                showToast('Only factories can create requests', 'error');
            }
        });
    }
});
