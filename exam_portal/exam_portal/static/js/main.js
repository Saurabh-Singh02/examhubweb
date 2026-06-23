// Auto-hide messages after 5 seconds
document.addEventListener('DOMContentLoaded', function() {
    const messages = document.querySelectorAll('.p-4.rounded-lg');
    messages.forEach(msg => {
        setTimeout(() => {
            msg.style.transition = 'opacity 0.5s';
            msg.style.opacity = '0';
            setTimeout(() => msg.remove(), 500);
        }, 5000);
    });
});

// Form validation helpers
function validateForm(formId) {
    const form = document.getElementById(formId);
    if (!form) return true;
    
    const inputs = form.querySelectorAll('input[required], select[required], textarea[required]');
    let valid = true;
    
    inputs.forEach(input => {
        if (!input.value.trim()) {
            input.classList.add('border-red-500');
            valid = false;
        } else {
            input.classList.remove('border-red-500');
        }
    });
    
    return valid;
}

// Number input with min/max
document.querySelectorAll('input[type="number"]').forEach(input => {
    input.addEventListener('change', function() {
        const min = parseFloat(this.getAttribute('min'));
        const max = parseFloat(this.getAttribute('max'));
        let value = parseFloat(this.value);
        
        if (!isNaN(min) && value < min) this.value = min;
        if (!isNaN(max) && value > max) this.value = max;
    });
});

// Confirmation dialog helper
function confirmAction(message, callback) {
    if (confirm(message)) {
        callback();
    }
}

// Search with debounce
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

// Load test statistics
async function loadTestStats() {
    try {
        const response = await fetch('/api/test-stats/');
        const data = await response.json();
        // Update UI with stats
        document.getElementById('totalTests')?.textContent = data.total_tests;
        document.getElementById('totalUsers')?.textContent = data.total_users;
        document.getElementById('totalQuestions')?.textContent = data.total_questions;
    } catch (error) {
        console.error('Error loading stats:', error);
    }
}