/**
 * Profile Page JavaScript
 * Handles modal interactions, form submissions, password strength, and toast notifications
 */

(function() {
    'use strict';

    // ========== Toast Notification System ==========
    
    class ToastManager {
        constructor(containerId = 'toast-container') {
            this.container = document.getElementById(containerId);
            if (!this.container) {
                this.container = document.createElement('div');
                this.container.id = containerId;
                this.container.className = 'toast-container';
                document.body.appendChild(this.container);
            }
        }

        show(message, type = 'info', duration = 5000) {
            const toast = document.createElement('div');
            toast.className = `toast toast--${type}`;
            
            const icons = {
                success: 'ri-checkbox-circle-line',
                error: 'ri-error-warning-line',
                warning: 'ri-alert-line',
                info: 'ri-information-line'
            };

            toast.innerHTML = `
                <i class="toast__icon ${icons[type] || icons.info}"></i>
                <span class="toast__message">${message}</span>
                <button class="toast__close" aria-label="Close">
                    <i class="ri-close-line"></i>
                </button>
            `;

            this.container.appendChild(toast);

            // Close button handler
            toast.querySelector('.toast__close').addEventListener('click', () => {
                this.dismiss(toast);
            });

            // Auto dismiss
            if (duration > 0) {
                setTimeout(() => this.dismiss(toast), duration);
            }

            return toast;
        }

        dismiss(toast) {
            toast.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }

        success(message, duration) {
            return this.show(message, 'success', duration);
        }

        error(message, duration) {
            return this.show(message, 'error', duration);
        }

        warning(message, duration) {
            return this.show(message, 'warning', duration);
        }

        info(message, duration) {
            return this.show(message, 'info', duration);
        }
    }

    // ========== Modal Manager ==========
    
    class ModalManager {
        constructor(toastManager) {
            this.toast = toastManager;
            this.activeModal = null;
            this.setupEventListeners();
        }

        setupEventListeners() {
            // Edit Profile button
            this.addClickHandler('edit-profile-btn', () => this.open('edit-profile-modal'));
            
            // Change Password button
            this.addClickHandler('change-password-btn', () => this.open('change-password-modal'));
            
            // Settings button (redirect)
            this.addClickHandler('settings-btn', () => {
                window.location.href = '/profile/settings';
            });

            // Cancel buttons
            this.addClickHandler('cancel-edit-btn', () => this.close('edit-profile-modal'));
            this.addClickHandler('cancel-password-btn', () => this.close('change-password-modal'));

            // Close button listeners
            document.querySelectorAll('.modal__close').forEach(btn => {
                btn.addEventListener('click', (e) => {
                    const modal = e.target.closest('.modal');
                    if (modal) this.close(modal.id);
                });
            });

            // Click on overlay to close
            document.querySelectorAll('.modal').forEach(modal => {
                modal.addEventListener('click', (e) => {
                    if (e.target === modal || e.target.classList.contains('modal__overlay')) {
                        this.close(modal.id);
                    }
                });
            });

            // Escape key to close
            document.addEventListener('keydown', (e) => {
                if (e.key === 'Escape' && this.activeModal) {
                    this.close(this.activeModal);
                }
            });
        }

        addClickHandler(id, handler) {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('click', handler);
            }
        }

        open(modalId) {
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.classList.add('active');
                document.body.style.overflow = 'hidden';
                this.activeModal = modalId;
                
                // Focus first input
                const firstInput = modal.querySelector('input:not([type="hidden"])');
                if (firstInput) {
                    setTimeout(() => firstInput.focus(), 100);
                }
            }
        }

        close(modalId) {
            const modal = document.getElementById(modalId);
            if (modal) {
                modal.classList.remove('active');
                document.body.style.overflow = '';
                this.activeModal = null;
            }
        }
    }

    // ========== Form Manager ==========
    
    class FormManager {
        constructor(modalManager, toastManager) {
            this.modal = modalManager;
            this.toast = toastManager;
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

            // Password toggle buttons
            document.querySelectorAll('.password-toggle').forEach(btn => {
                btn.addEventListener('click', (e) => this.togglePasswordVisibility(e));
            });
        }

        togglePasswordVisibility(e) {
            const btn = e.currentTarget;
            const targetId = btn.dataset.target;
            const input = document.getElementById(targetId);
            const icon = btn.querySelector('i');

            if (input) {
                if (input.type === 'password') {
                    input.type = 'text';
                    icon.className = 'ri-eye-off-line';
                } else {
                    input.type = 'password';
                    icon.className = 'ri-eye-line';
                }
            }
        }

        async handleEditProfile(e) {
            e.preventDefault();
            
            const form = e.target;
            const submitBtn = form.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            
            // Disable button and show loading
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="ri-loader-4-line ri-spin"></i> Saving...';

            const formData = new FormData(form);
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
                    this.toast.success('Profile updated successfully!');
                    this.modal.close('edit-profile-modal');
                    // Reload page after short delay
                    setTimeout(() => location.reload(), 1500);
                } else {
                    this.toast.error(result.message || 'Failed to update profile');
                }
            } catch (error) {
                console.error('Profile update error:', error);
                this.toast.error('An error occurred while updating your profile');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }
        }

        async handleChangePassword(e) {
            e.preventDefault();
            
            const form = e.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData);

            // Client-side validation
            if (data.new_password !== data.confirm_password) {
                this.toast.error('New passwords do not match');
                return;
            }

            if (data.new_password.length < 6) {
                this.toast.error('New password must be at least 6 characters long');
                return;
            }

            const submitBtn = form.querySelector('button[type="submit"]');
            const originalText = submitBtn.innerHTML;
            
            submitBtn.disabled = true;
            submitBtn.innerHTML = '<i class="ri-loader-4-line ri-spin"></i> Changing...';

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
                    this.toast.success('Password changed successfully!');
                    this.modal.close('change-password-modal');
                    form.reset();
                } else {
                    this.toast.error(result.message || 'Failed to change password');
                }
            } catch (error) {
                console.error('Password change error:', error);
                this.toast.error('An error occurred while changing your password');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }
        }
    }

    // ========== Password Strength Meter ==========
    
    class PasswordStrengthMeter {
        constructor() {
            this.passwordInput = document.getElementById('new-password');
            this.strengthBar = document.querySelector('.password-strength__bar');
            this.strengthText = document.getElementById('password-strength-text');
            
            if (this.passwordInput && this.strengthBar) {
                this.setupListener();
            }
        }

        setupListener() {
            this.passwordInput.addEventListener('input', () => {
                this.updateStrength(this.passwordInput.value);
            });
        }

        updateStrength(password) {
            const strength = this.calculateStrength(password);
            
            // Update bar width and color
            this.strengthBar.style.width = `${strength.percent}%`;
            this.strengthBar.style.backgroundColor = strength.color;
            
            // Update text
            if (this.strengthText) {
                this.strengthText.textContent = strength.label;
                this.strengthText.style.color = strength.color;
            }
        }

        calculateStrength(password) {
            let score = 0;
            
            if (password.length === 0) {
                return { percent: 0, color: '#e5e7eb', label: '' };
            }
            
            // Length scoring
            if (password.length >= 6) score += 20;
            if (password.length >= 8) score += 10;
            if (password.length >= 12) score += 10;
            
            // Character type scoring
            if (/[a-z]/.test(password)) score += 15;
            if (/[A-Z]/.test(password)) score += 15;
            if (/[0-9]/.test(password)) score += 15;
            if (/[^a-zA-Z0-9]/.test(password)) score += 15;
            
            // Determine strength level
            if (score < 30) {
                return { percent: 25, color: '#ef4444', label: 'Weak' };
            } else if (score < 50) {
                return { percent: 50, color: '#f59e0b', label: 'Fair' };
            } else if (score < 70) {
                return { percent: 75, color: '#3b82f6', label: 'Good' };
            } else {
                return { percent: 100, color: '#10b981', label: 'Strong' };
            }
        }
    }

    // ========== Initialize on DOM Ready ==========
    
    document.addEventListener('DOMContentLoaded', () => {
        // Add slideOut animation to stylesheet
        const style = document.createElement('style');
        style.textContent = `
            @keyframes slideOut {
                from { transform: translateX(0); opacity: 1; }
                to { transform: translateX(100%); opacity: 0; }
            }
            .ri-spin {
                animation: spin 1s linear infinite;
            }
            @keyframes spin {
                from { transform: rotate(0deg); }
                to { transform: rotate(360deg); }
            }
        `;
        document.head.appendChild(style);

        // Initialize managers
        const toastManager = new ToastManager();
        const modalManager = new ModalManager(toastManager);
        const formManager = new FormManager(modalManager, toastManager);
        const passwordMeter = new PasswordStrengthMeter();

        // Expose toast manager globally for other scripts
        window.toast = toastManager;
    });

})();
