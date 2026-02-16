// FactoryRescue Landing Page
const Landing = {
    // Initialize landing page
    init() {
        this.initParticles();
        this.initCounters();
        this.initScrollAnimations();
    },

    // Initialize hero particles
    initParticles() {
        const particlesContainer = document.getElementById('particles');
        if (!particlesContainer) return;

        const particleCount = 30;
        
        for (let i = 0; i < particleCount; i++) {
            const particle = document.createElement('div');
            particle.className = 'particle';
            particle.style.cssText = `
                position: absolute;
                width: ${Math.random() * 4 + 2}px;
                height: ${Math.random() * 4 + 2}px;
                background: rgba(25, 118, 210, ${Math.random() * 0.5 + 0.2});
                border-radius: 50%;
                left: ${Math.random() * 100}%;
                top: ${Math.random() * 100}%;
                animation: float ${Math.random() * 10 + 10}s linear infinite;
                animation-delay: ${Math.random() * 5}s;
            `;
            particlesContainer.appendChild(particle);
        }

        // Add particle animation keyframes
        if (!document.getElementById('particle-styles')) {
            const style = document.createElement('style');
            style.id = 'particle-styles';
            style.textContent = `
                @keyframes float {
                    0% { transform: translateY(0) translateX(0); opacity: 0; }
                    10% { opacity: 1; }
                    90% { opacity: 1; }
                    100% { transform: translateY(-100vh) translateX(50px); opacity: 0; }
                }
            `;
            document.head.appendChild(style);
        }
    },

    // Initialize counter animations
    initCounters() {
        const counters = document.querySelectorAll('.stat-value[data-count]');
        
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    this.animateCounter(entry.target);
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.5 });

        counters.forEach(counter => observer.observe(counter));
    },

    // Animate counter
    animateCounter(element) {
        const target = parseInt(element.dataset.count);
        const duration = 2000;
        const start = 0;
        const startTime = performance.now();

        const updateCounter = (currentTime) => {
            const elapsed = currentTime - startTime;
            const progress = Math.min(elapsed / duration, 1);
            
            // Easing function
            const easeOutQuart = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(start + (target - start) * easeOutQuart);
            
            element.textContent = current + (target === 98 ? '%' : '+');
            
            if (progress < 1) {
                requestAnimationFrame(updateCounter);
            }
        };

        requestAnimationFrame(updateCounter);
    },

    // Initialize scroll animations
    initScrollAnimations() {
        const observer = new IntersectionObserver((entries) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    entry.target.classList.add('animate-in');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.1 });

        // Observe sections
        document.querySelectorAll('.problem-card, .step-card, .feature-card').forEach(el => {
            el.style.opacity = '0';
            el.style.transform = 'translateY(30px)';
            el.style.transition = 'opacity 0.6s ease, transform 0.6s ease';
            observer.observe(el);
        });

        // Add animation class
        document.addEventListener('scroll', () => {
            document.querySelectorAll('.problem-card, .step-card, .feature-card').forEach(el => {
                if (el.style.opacity === '0') {
                    const rect = el.getBoundingClientRect();
                    if (rect.top < window.innerHeight * 0.85) {
                        el.style.opacity = '1';
                        el.style.transform = 'translateY(0)';
                    }
                }
            });
        });
    },

    // Load workshops for the workshops page
    async loadWorkshops() {
        const grid = document.getElementById('workshopsGrid');
        if (!grid) return;

        try {
            const data = await Api.workshops.getAll({ per_page: 50 });
            
            if (data.workshops && data.workshops.length > 0) {
                grid.innerHTML = data.workshops.map(workshop => this.renderWorkshopCard(workshop)).join('');
            } else {
                grid.innerHTML = '<p class="no-results">No workshops found.</p>';
            }
        } catch (error) {
            grid.innerHTML = '<p class="error">Failed to load workshops. Please try again.</p>';
        }
    },

    // Helper function to convert string to array
    parseToArray(value) {
        if (!value) return [];
        if (Array.isArray(value)) return value;
        if (typeof value === 'string') {
            // Split by comma and trim whitespace
            return value.split(',').map(s => s.trim()).filter(s => s);
        }
        return [];
    },

    // Render workshop card
    renderWorkshopCard(workshop) {
        const materials = this.parseToArray(workshop.supported_materials);
        const machines = this.parseToArray(workshop.machines_available);
        
        return `
            <div class="workshop-card">
                <div class="workshop-header">
                    <div>
                        <div class="workshop-name">${workshop.user?.name || 'Workshop'}</div>
                        <div class="workshop-rating">⭐ ${workshop.reliability_score || 0}% Reliability</div>
                    </div>
                </div>
                <div class="workshop-details">
                    <div class="detail-item">
                        <span class="detail-icon">⚙️</span>
                        <span>${machines.slice(0, 3).join(', ')}${machines.length > 3 ? '...' : ''}</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-icon">⏱️</span>
                        <span>Avg. Delivery: ${workshop.avg_delivery_time || 48} hours</span>
                    </div>
                    <div class="detail-item">
                        <span class="detail-icon">📦</span>
                        <span>${workshop.past_jobs_count || 0} jobs completed</span>
                    </div>
                </div>
                <div class="materials-list">
                    ${materials.slice(0, 5).map(m => `<span class="material-tag">${m}</span>`).join('')}
                    ${materials.length > 5 ? `<span class="material-tag">+${materials.length - 5}</span>` : ''}
                </div>
            </div>
        `;
    }

};

// Export for use in other files
window.Landing = Landing;

// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    Landing.init();
    
    // Load workshops if on workshops page
    const workshopsPage = document.getElementById('page-workshops');
    if (workshopsPage && workshopsPage.style.display !== 'none') {
        Landing.loadWorkshops();
    }
});
