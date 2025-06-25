// Main JavaScript functionality
document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    const tooltipList = tooltipTriggerList.map(function(tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
    
    // Form validation
    const forms = document.querySelectorAll('.needs-validation');
    Array.prototype.slice.call(forms).forEach(function(form) {
        form.addEventListener('submit', function(event) {
            if (!form.checkValidity()) {
                event.preventDefault();
                event.stopPropagation();
            }
            form.classList.add('was-validated');
        }, false);
    });
    
    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });
    
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert:not(.alert-permanent)');
    alerts.forEach(alert => {
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alert);
            bsAlert.close();
        }, 5000);
    });
    
    // Loading states for forms
    const submitButtons = document.querySelectorAll('button[type="submit"]');
    submitButtons.forEach(button => {
        button.addEventListener('click', function() {
            const form = this.closest('form');
            if (form && form.checkValidity()) {
                this.innerHTML = '<span class="spinner-border spinner-border-sm me-2"></span>Processing...';
                this.disabled = true;
            }
        });
    });
    
    // Course enrollment confirmation
    const enrollmentForms = document.querySelectorAll('form[action*="process_payment"]');
    enrollmentForms.forEach(form => {
        form.addEventListener('submit', function(e) {
            const courseTitle = this.closest('.card').querySelector('.card-title, h5')?.textContent;
            if (courseTitle && !confirm(`Are you sure you want to enroll in "${courseTitle}"?`)) {
                e.preventDefault();
            }
        });
    });
    
    // Video player enhancements
    const videoContainers = document.querySelectorAll('.video-container');
    videoContainers.forEach(container => {
        const iframe = container.querySelector('iframe');
        if (iframe) {
            iframe.addEventListener('load', function() {
                // Track video loads
                console.log('Video loaded:', this.title);
            });
        }
    });
    
    // Progress tracking simulation
    if (document.querySelector('.dashboard-header')) {
        // Simulate progress updates
        setTimeout(() => {
            updateProgressBar();
        }, 2000);
    }
    
    // Search functionality (if implemented)
    const searchInput = document.querySelector('input[type="search"]');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(handleSearch, 300));
    }
});

// Utility functions
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function handleSearch(event) {
    const query = event.target.value.toLowerCase();
    const courseCards = document.querySelectorAll('.card');
    
    courseCards.forEach(card => {
        const title = card.querySelector('.card-title')?.textContent.toLowerCase();
        const description = card.querySelector('.card-text')?.textContent.toLowerCase();
        
        if (title?.includes(query) || description?.includes(query)) {
            card.style.display = 'block';
        } else {
            card.style.display = 'none';
        }
    });
}

function updateProgressBar() {
    const progressBar = document.querySelector('.progress-bar');
    if (progressBar) {
        const currentProgress = parseInt(progressBar.style.width) || 25;
        const newProgress = Math.min(currentProgress + 10, 100);
        
        progressBar.style.width = newProgress + '%';
        progressBar.textContent = newProgress + '%';
        
        if (newProgress < 100) {
            setTimeout(updateProgressBar, 5000);
        }
    }
}

// Global utility functions
window.showNotification = function(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        setTimeout(() => {
            const bsAlert = new bootstrap.Alert(alertDiv);
            bsAlert.close();
        }, 3000);
    }
};

window.confirmAction = function(message, callback) {
    if (confirm(message)) {
        callback();
    }
};
