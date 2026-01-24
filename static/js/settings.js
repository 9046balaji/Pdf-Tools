/**
 * Settings Management JavaScript
 * Handles tab navigation, form submissions, and API interactions
 */

// ========== Tab Navigation Manager ==========

class SettingsTabManager {
    constructor() {
        this.setupTabNavigation();
        this.setupDeepLinking();
    }

    setupTabNavigation() {
        const tabLinks = document.querySelectorAll('.settings__nav-link');
        const tabContents = document.querySelectorAll('.settings__tab');

        tabLinks.forEach(link => {
            link.addEventListener('click', (e) => {
                e.preventDefault();

                const tabId = link.dataset.tab;
                const tabContent = document.getElementById(`${tabId}-tab`);

                if (!tabContent) return;

                // Remove active class from all tabs
                tabLinks.forEach(l => l.parentElement.classList.remove('active'));
                tabContents.forEach(content => content.classList.remove('active'));

                // Set active class on clicked tab
                link.parentElement.classList.add('active');
                tabContent.classList.add('active');

                // Update URL hash for deep linking
                window.location.hash = tabId;
            });
        });
    }

    setupDeepLinking() {
        const hash = window.location.hash.substring(1);
        if (hash) {
            const activeTab = document.querySelector(`.settings__nav-link[data-tab="${hash}"]`);
            if (activeTab) {
                activeTab.click();
            }
        }
    }
}

// ========== Modal Management ==========

class SettingsModalManager {
    constructor() {
        this.setupEventListeners();
    }

    setupEventListeners() {
        const changePasswordBtn = document.getElementById('change-password-btn');
        if (changePasswordBtn) {
            changePasswordBtn.addEventListener('click', () => this.openModal('change-password-modal'));
        }

        document.getElementById('cancel-password-btn')?.addEventListener('click', () => {
            this.closeModal('change-password-modal');
        });

        document.querySelectorAll('.modal__close').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const modal = e.target.closest('.modal');
                if (modal) {
                    this.closeModal(modal.id);
                }
            });
        });

        document.querySelectorAll('.modal').forEach(modal => {
            modal.addEventListener('click', (e) => {
                if (e.target === modal || e.target.classList.contains('modal__overlay')) {
                    this.closeModal(modal.id);
                }
            });
        });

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

class SettingsFormManager {
    constructor(modalManager) {
        this.modalManager = modalManager;
        this.setupFormListeners();
    }

    setupFormListeners() {
        // Change Password Form
        const passwordForm = document.getElementById('change-password-form');
        if (passwordForm) {
            passwordForm.addEventListener('submit', (e) => this.handleChangePassword(e));
        }

        // Save Preferences Button
        const savePreferencesBtn = document.getElementById('save-preferences-btn');
        if (savePreferencesBtn) {
            savePreferencesBtn.addEventListener('click', () => this.handleSavePreferences());
        }

        // Save Notifications Button
        const saveNotificationsBtn = document.getElementById('save-notifications-btn');
        if (saveNotificationsBtn) {
            saveNotificationsBtn.addEventListener('click', () => this.handleSaveNotifications());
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

    async handleSavePreferences() {
        const settings = {
            language: document.getElementById('language').value,
            timezone: document.getElementById('timezone').value
        };

        try {
            const response = await fetch('/api/user/settings', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(settings)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Preferences saved successfully!', 'success');
            } else {
                this.showNotification('Error: ' + (result.message || 'Unknown error'), 'error');
            }
        } catch (error) {
            this.showNotification('Error saving preferences: ' + error.message, 'error');
            console.error('Preferences save error:', error);
        }
    }

    async handleSaveNotifications() {
        const settings = {
            email_notifications: document.getElementById('email-notifications').checked,
            in_app_notifications: document.getElementById('in-app-notifications').checked,
            file_processing_notifications: document.getElementById('file-processing-notifications').checked,
            promotional_emails: document.getElementById('promotional-emails').checked
        };

        try {
            const response = await fetch('/api/user/settings', {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(settings)
            });

            const result = await response.json();

            if (result.success) {
                this.showNotification('Notification settings saved successfully!', 'success');
            } else {
                this.showNotification('Error: ' + (result.message || 'Unknown error'), 'error');
            }
        } catch (error) {
            this.showNotification('Error saving notification settings: ' + error.message, 'error');
            console.error('Notification save error:', error);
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
    const tabManager = new SettingsTabManager();
    const modalManager = new SettingsModalManager();
    const formManager = new SettingsFormManager(modalManager);
    const passwordStrengthMeter = new PasswordStrengthMeter();
});
