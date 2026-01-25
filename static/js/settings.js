/**
 * Settings Page JavaScript
 * Handles tab navigation, form submissions, modals, and API interactions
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

            toast.querySelector('.toast__close').addEventListener('click', () => {
                this.dismiss(toast);
            });

            if (duration > 0) {
                setTimeout(() => this.dismiss(toast), duration);
            }

            return toast;
        }

        dismiss(toast) {
            if (!toast || !toast.parentNode) return;
            toast.style.animation = 'slideOut 0.3s ease forwards';
            setTimeout(() => toast.remove(), 300);
        }

        success(message, duration) { return this.show(message, 'success', duration); }
        error(message, duration) { return this.show(message, 'error', duration); }
        warning(message, duration) { return this.show(message, 'warning', duration); }
        info(message, duration) { return this.show(message, 'info', duration); }
    }

    // ========== Tab Navigation Manager ==========
    
    class TabManager {
        constructor() {
            this.tabLinks = document.querySelectorAll('.settings-nav__link');
            this.tabContents = document.querySelectorAll('.settings-tab');
            this.setupNavigation();
            this.handleDeepLink();
        }

        setupNavigation() {
            this.tabLinks.forEach(link => {
                link.addEventListener('click', (e) => {
                    e.preventDefault();
                    const tabId = link.dataset.tab;
                    this.activateTab(tabId);
                    window.location.hash = tabId;
                });
            });
        }

        handleDeepLink() {
            const hash = window.location.hash.substring(1);
            if (hash) {
                this.activateTab(hash);
            }
        }

        activateTab(tabId) {
            const targetTab = document.getElementById(`${tabId}-tab`);
            const targetLink = document.querySelector(`.settings-nav__link[data-tab="${tabId}"]`);
            
            if (!targetTab || !targetLink) return;

            // Deactivate all tabs and links
            this.tabLinks.forEach(l => l.classList.remove('active'));
            this.tabContents.forEach(c => c.classList.remove('active'));

            // Activate selected
            targetLink.classList.add('active');
            targetTab.classList.add('active');
        }
    }

    // ========== Modal Manager ==========
    
    class ModalManager {
        constructor(toast) {
            this.toast = toast;
            this.activeModal = null;
            this.confirmCallback = null;
            this.setupEventListeners();
        }

        setupEventListeners() {
            // Change Password button
            this.addClickHandler('change-password-btn', () => this.open('change-password-modal'));
            
            // Logout all sessions
            this.addClickHandler('logout-all-btn', () => {
                this.confirm('Log Out All Sessions', 
                    'Are you sure you want to log out of all other sessions? You will remain logged in on this device.',
                    () => this.handleLogoutAll()
                );
            });

            // Export data
            this.addClickHandler('export-data-btn', () => this.handleExportData());

            // Delete all files
            this.addClickHandler('delete-files-btn', () => {
                this.confirm('Delete All Files',
                    'Are you sure you want to permanently delete all your files? This action cannot be undone.',
                    () => this.handleDeleteFiles()
                );
            });

            // Delete account
            this.addClickHandler('delete-account-btn', () => {
                this.confirm('Delete Account',
                    'Are you sure you want to permanently delete your account? All your data will be lost and this action cannot be undone.',
                    () => this.handleDeleteAccount()
                );
            });

            // Cancel buttons
            this.addClickHandler('cancel-password-btn', () => this.close('change-password-modal'));
            this.addClickHandler('confirm-cancel-btn', () => this.close('confirm-modal'));
            this.addClickHandler('confirm-action-btn', () => {
                if (this.confirmCallback) {
                    this.confirmCallback();
                }
                this.close('confirm-modal');
            });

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
                this.confirmCallback = null;
            }
        }

        confirm(title, message, callback) {
            const titleEl = document.getElementById('confirm-modal-title');
            const messageEl = document.getElementById('confirm-modal-message');
            
            if (titleEl) titleEl.innerHTML = `<i class="ri-error-warning-line"></i> ${title}`;
            if (messageEl) messageEl.textContent = message;
            
            this.confirmCallback = callback;
            this.open('confirm-modal');
        }

        async handleLogoutAll() {
            try {
                const response = await fetch('/api/user/logout-all-sessions', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                if (result.success) {
                    this.toast.success('All other sessions have been logged out');
                } else {
                    this.toast.error(result.message || 'Failed to log out sessions');
                }
            } catch (error) {
                this.toast.error('An error occurred');
            }
        }

        async handleExportData() {
            this.toast.info('Preparing your data export...');
            try {
                const response = await fetch('/api/user/export-data');
                if (response.ok) {
                    const blob = await response.blob();
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.href = url;
                    a.download = 'my-data-export.zip';
                    document.body.appendChild(a);
                    a.click();
                    document.body.removeChild(a);
                    window.URL.revokeObjectURL(url);
                    this.toast.success('Data export downloaded successfully');
                } else {
                    this.toast.error('Failed to export data');
                }
            } catch (error) {
                this.toast.error('An error occurred while exporting data');
            }
        }

        async handleDeleteFiles() {
            try {
                const response = await fetch('/api/user/delete-all-files', {
                    method: 'DELETE',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                if (result.success) {
                    this.toast.success('All files have been deleted');
                } else {
                    this.toast.error(result.message || 'Failed to delete files');
                }
            } catch (error) {
                this.toast.error('An error occurred');
            }
        }

        async handleDeleteAccount() {
            try {
                const response = await fetch('/api/user/delete-account', {
                    method: 'DELETE',
                    headers: { 'Content-Type': 'application/json' }
                });
                const result = await response.json();
                if (result.success) {
                    this.toast.success('Your account has been deleted');
                    setTimeout(() => window.location.href = '/', 2000);
                } else {
                    this.toast.error(result.message || 'Failed to delete account');
                }
            } catch (error) {
                this.toast.error('An error occurred');
            }
        }
    }

    // ========== Form Manager ==========
    
    class FormManager {
        constructor(modalManager, toast) {
            this.modal = modalManager;
            this.toast = toast;
            this.setupFormListeners();
        }

        setupFormListeners() {
            // Change Password Form
            const passwordForm = document.getElementById('change-password-form');
            if (passwordForm) {
                passwordForm.addEventListener('submit', (e) => this.handleChangePassword(e));
            }

            // Save buttons
            this.addClickHandler('save-privacy-btn', () => this.handleSavePrivacy());
            this.addClickHandler('save-notifications-btn', () => this.handleSaveNotifications());
            this.addClickHandler('save-preferences-btn', () => this.handleSavePreferences());

            // Password toggle buttons
            document.querySelectorAll('.password-toggle').forEach(btn => {
                btn.addEventListener('click', (e) => this.togglePasswordVisibility(e));
            });
        }

        addClickHandler(id, handler) {
            const element = document.getElementById(id);
            if (element) {
                element.addEventListener('click', handler);
            }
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

        async handleChangePassword(e) {
            e.preventDefault();
            
            const form = e.target;
            const formData = new FormData(form);
            const data = Object.fromEntries(formData);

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
                    headers: { 'Content-Type': 'application/json' },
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
                this.toast.error('An error occurred while changing your password');
            } finally {
                submitBtn.disabled = false;
                submitBtn.innerHTML = originalText;
            }
        }

        async handleSavePrivacy() {
            const settings = {
                profile_visibility: document.getElementById('profile-visibility')?.value,
                show_email: document.getElementById('show-email')?.checked,
                show_activity: document.getElementById('show-activity')?.checked
            };

            await this.saveSettings(settings, 'Privacy settings saved successfully');
        }

        async handleSaveNotifications() {
            const settings = {
                email_notifications: document.getElementById('email-notifications')?.checked,
                file_notifications: document.getElementById('file-notifications')?.checked,
                promo_emails: document.getElementById('promo-emails')?.checked,
                in_app_notifications: document.getElementById('in-app-notifications')?.checked
            };

            await this.saveSettings(settings, 'Notification settings saved successfully');
        }

        async handleSavePreferences() {
            const settings = {
                language: document.getElementById('language')?.value,
                timezone: document.getElementById('timezone')?.value,
                theme: document.querySelector('input[name="theme"]:checked')?.value
            };

            await this.saveSettings(settings, 'Preferences saved successfully');
            
            // Apply theme immediately
            if (settings.theme) {
                this.applyTheme(settings.theme);
            }
        }

        async saveSettings(settings, successMessage) {
            try {
                const response = await fetch('/api/user/settings', {
                    method: 'PUT',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(settings)
                });

                const result = await response.json();

                if (result.success) {
                    this.toast.success(successMessage);
                } else {
                    this.toast.error(result.message || 'Failed to save settings');
                }
            } catch (error) {
                this.toast.error('An error occurred while saving settings');
            }
        }

        applyTheme(theme) {
            const root = document.documentElement;
            if (theme === 'dark') {
                root.setAttribute('data-theme', 'dark');
            } else if (theme === 'light') {
                root.removeAttribute('data-theme');
            } else if (theme === 'system') {
                const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
                if (prefersDark) {
                    root.setAttribute('data-theme', 'dark');
                } else {
                    root.removeAttribute('data-theme');
                }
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
            this.strengthBar.style.width = `${strength.percent}%`;
            this.strengthBar.style.backgroundColor = strength.color;
            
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
            
            if (password.length >= 6) score += 20;
            if (password.length >= 8) score += 10;
            if (password.length >= 12) score += 10;
            if (/[a-z]/.test(password)) score += 15;
            if (/[A-Z]/.test(password)) score += 15;
            if (/[0-9]/.test(password)) score += 15;
            if (/[^a-zA-Z0-9]/.test(password)) score += 15;
            
            if (score < 30) return { percent: 25, color: '#ef4444', label: 'Weak' };
            if (score < 50) return { percent: 50, color: '#f59e0b', label: 'Fair' };
            if (score < 70) return { percent: 75, color: '#3b82f6', label: 'Good' };
            return { percent: 100, color: '#10b981', label: 'Strong' };
        }
    }

    // ========== Initialize on DOM Ready ==========
    
    document.addEventListener('DOMContentLoaded', () => {
        // Add animations to stylesheet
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
        const toast = new ToastManager();
        const tabManager = new TabManager();
        const modalManager = new ModalManager(toast);
        const formManager = new FormManager(modalManager, toast);
        const passwordMeter = new PasswordStrengthMeter();

        // Expose toast manager globally
        window.toast = toast;
    });

})();
