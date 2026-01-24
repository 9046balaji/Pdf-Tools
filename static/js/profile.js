/**
 * Profile Management JavaScript
 * Handles modal interactions, form submissions, and password strength meter
 */

// ========== Modal Management ==========

class ModalManager {
    constructor() {
        this.setupEventListeners();
    }

    setupEventListeners() {
        // Edit Profile button
        const editProfileBtn = document.getElementById('edit-profile-btn');
        if (editProfileBtn) {
            editProfileBtn.addEventListener('click', () => this.openModal('edit-profile-modal'));
        }

        // Change Password button
        const changePasswordBtn = document.getElementById('change-password-btn');
        if (changePasswordBtn) {
            changePasswordBtn.addEventListener('click', () => this.openModal('change-password-modal'));
        }

        // Settings button
        const settingsBtn = document.getElementById('settings-btn');
        if (settingsBtn) {
            settingsBtn.addEventListener('click', () => {
                window.location.href = '/profile/settings';
            });
        }

        // Cancel buttons
        document.getElementById('cancel-edit-btn')?.addEventListener('click', () => this.closeModal('edit-profile-modal'));
        document.getElementById('cancel-password-btn')?.addEventListener('click', () => this.closeModal('change-password-modal'));

        // Close button listeners
        document.querySelectorAll('.modal__close').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const modal = e.target.closest('.modal');
                if (modal) {
                    this.closeModal(modal.id);
                }
            });
        });

        // Click outside to close
        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal || e.target.classList.contains('modal__overlay')) {
                    this.closeModal(modal.id);
                }
            });
        });

        // Escape key to close
        document.addEventListener('keydown', (e) => {
            if (e.key === 'Escape') {
                document.querySelectorAll('.modal.active').forEach(modal => {
                    this.closeModal(modal.id);
                });
            }
        });
    }

    openModal(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('active');
            document.body.style.overflow = 'hidden';
        }
    }

    closeModal(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.remove('active');
            document.body.style.overflow = '';
        }
    }
}

// ========== Form Handling ==========

class FormManager {
    constructor(modalManager) {
        this.modalManager = modalManager;
        this.setupFormListeners();
    }

    setupFormListeners() {
        // Edit Profile Form
        const editForm = document.getElementById('edit-profile-form');
        if (editForm) {
            editForm.addEventListener('submit', (e) => this.handleEditProfile(e));
        }

        // Change Password Form
        const passwordForm = document.getElementById('change-password-form');
        if (passwordForm) {
            passwordForm.addEventListener('submit', (e) => this.handleChangePassword(e));
        }
    }

    async handleEditProfile(e) {
        e.preventDefault();

        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData);

        try {
            const response = await fetch('/api/user/profile', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Profile updated successfully!', 'success');
                this.modalManager.closeModal('edit-profile-modal');
                // Reload page after short delay
                setTimeout(() => location.reload(), 1000);
            } else {
                this.showNotification('Error: ' + (result.message || 'Unknown error'), 'error');
            }
        } catch (error) {
            this.showNotification('Error updating profile: ' + error.message, 'error');
            console.error('Profile update error:', error);
        }
    }

    async handleChangePassword(e) {
        e.preventDefault();

        const formData = new FormData(e.target);
        const data = Object.fromEntries(formData);

        // Validate passwords match
        if (data.new_password !== data.confirm_password) {
            this.showNotification('New passwords do not match!', 'error');
            return;
        }

        // Validate password length
        if (data.new_password.length < 6) {
            this.showNotification('New password must be at least 6 characters long!', 'error');
            return;
        }

        try {
            const response = await fetch('/api/user/change-password', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(data)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Password changed successfully!', 'success');
                this.modalManager.closeModal('change-password-modal');
                e.target.reset();
            } else {
                this.showNotification('Error: ' + (result.message || 'Unknown error'), 'error');
            }
        } catch (error) {
            this.showNotification('Error changing password: ' + error.message, 'error');
            console.error('Password change error:', error);
        }
    }

    showNotification(message, type = 'info') {
        // Use native alert for now, can be enhanced with toast notifications
        if (type === 'error') {
            alert('❌ ' + message);
        } else if (type === 'success') {
            alert('✅ ' + message);
        } else {
            alert('ℹ️ ' + message);
        }
    }
}

// ========== Password Strength Meter ==========

class PasswordStrengthMeter {
    constructor() {
        this.setupListener();
    }

    setupListener() {
        const passwordInput = document.getElementById('new-password');
        if (passwordInput) {
            passwordInput.addEventListener('input', () => this.updateStrength());
        }
    }

    updateStrength() {
        const password = document.getElementById('new-password').value;
        const strengthMeter = document.querySelector('.password-strength-meter');
        const strengthText = document.querySelector('.password-strength-text');

        if (!strengthMeter || !strengthText) return;

        let strength = 0;
        let strengthLevel = 'Weak';
        let color = '#ef4444'; // Red

        // Calculate strength
        if (password.length >= 8) strength++;
        if (/[A-Z]/.test(password)) strength++;
        if (/[a-z]/.test(password)) strength++;
        if (/[0-9]/.test(password)) strength++;
        if (/[^A-Za-z0-9]/.test(password)) strength++;

        // Set level and color based on strength
        if (strength < 2) {
            strengthLevel = 'Weak';
            color = '#ef4444'; // Red
        } else if (strength < 4) {
            strengthLevel = 'Medium';
            color = '#f59e0b'; // Amber
        } else {
            strengthLevel = 'Strong';
            color = '#10b981'; // Green
        }

        // Update meter
        strengthMeter.style.width = (strength * 20) + '%';
        strengthMeter.style.backgroundColor = color;
        strengthText.textContent = strengthLevel;
        strengthText.style.color = color;
    }
}

// ========== Initialize ==========

document.addEventListener('DOMContentLoaded', () => {
    const modalManager = new ModalManager();
    const formManager = new FormManager(modalManager);
    const passwordStrengthMeter = new PasswordStrengthMeter();
});
