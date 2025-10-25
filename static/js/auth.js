/**
 * Authentication management for PDF Tool
 * Handles login, registration, and session management
 */

const Auth = {
  // Check if user is authenticated
  async isAuthenticated() {
    try {
      const response = await fetch('/api/auth/status', {
        method: 'GET',
        credentials: 'include',
        headers: {
          'Accept': 'application/json'
        }
      });
      
      // The endpoint now always returns 200
      if (response.ok) {
        const data = await response.json();
        return data.authenticated === true;
      }
      return false;
    } catch (error) {
      console.error('Error checking authentication:', error);
      return false;
    }
  },
    
  // Helper to safely parse JSON responses
  async _parseJsonResponse(response) {
    const contentType = response.headers.get('content-type') || '';
    if (!contentType.includes('application/json')) {
      const text = await response.text();
      console.error('Unexpected response content-type:', contentType);
      console.error('Response body:', text.slice(0, 500));
      throw new Error(`Expected JSON but got ${contentType}`);
    }
    return await response.json();
  },

  // Login user
  async login(username, password, rememberMe = false) {
    try {
      const response = await fetch('/login', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          username,
          password,
          remember: rememberMe
        })
      });
            
      const data = await this._parseJsonResponse(response);
            
      if (response.ok) {
        return { success: true, user: data.user };
      } else {
        return { success: false, error: data.error || data.message || 'Login failed' };
      }
    } catch (error) {
      console.error('Login error:', error);
      return { success: false, error: error.message || 'Network error occurred' };
    }
  },
    
  // Register user
  async register(username, email, password) {
    try {
      const response = await fetch('/register', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        },
        body: JSON.stringify({
          username,
          email,
          password
        })
      });
            
      const data = await this._parseJsonResponse(response);
            
      if (response.ok) {
        return { success: true };
      } else {
        return { success: false, error: data.error || data.message || 'Registration failed' };
      }
    } catch (error) {
      console.error('Register error:', error);
      return { success: false, error: error.message || 'Network error occurred' };
    }
  },
    
  // Logout user
  async logout() {
    try {
      // Use POST method to match the backend route
      const response = await fetch('/logout', { 
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Accept': 'application/json'
        }
      });
      
      if (response.ok || response.status === 401) {
        // Try to parse JSON if available, but don't fail if not
        try {
          await this._parseJsonResponse(response);
        } catch (e) {
          console.warn('Logout response not JSON, but logout may still be successful');
        }
        return response.ok;
      }
      return false;
    } catch (error) {
      console.error('Logout error:', error);
      return false;
    }
  },

  // Get current user
  async getCurrentUser() {
    try {
      const response = await fetch('/api/auth/me', {
        method: 'GET',
        credentials: 'include',
        headers: {
          'Accept': 'application/json'
        }
      });
      if (response.ok) {
        return await this._parseJsonResponse(response);
      }
      return null;
    } catch (error) {
      console.error('Get current user error:', error);
      return null;
    }
  }
};

// Setup authentication for login page
document.addEventListener('DOMContentLoaded', () => {
  const loginForm = document.querySelector('#login-form');
  if (loginForm) {
    setupLoginForm(loginForm);
  }
    
  // Look for the registration form - try multiple selectors
  let registerForm = document.querySelector('#register-form');
  if (!registerForm) {
    registerForm = document.querySelector('form[name="register"]');
  }
  if (!registerForm) {
    // Fallback: find form by checking if page is register page
    const registerPageForms = Array.from(document.querySelectorAll('form')).filter(form => {
      const h1 = form.closest('body')?.querySelector('h1');
      return h1 && h1.textContent.includes('Register');
    });
    if (registerPageForms.length > 0) {
      registerForm = registerPageForms[0];
    }
  }
  
  if (registerForm) {
    setupRegisterForm(registerForm);
  }
});

function setupLoginForm(form) {
  const usernameInput = form.querySelector('#username');
  const passwordInput = form.querySelector('#password');
  const rememberInput = form.querySelector('#remember');
  const submitButton = form.querySelector('button[type="submit"]');
    
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
        
    // Show loading state
    if (submitButton) {
      submitButton.disabled = true;
      const originalText = submitButton.textContent;
      submitButton.textContent = 'Signing in...';
    }
        
    try {
      const result = await Auth.login(
        usernameInput.value,
        passwordInput.value,
        rememberInput ? rememberInput.checked : false
      );
            
      if (result.success) {
        showMessage('Login successful! Redirecting...', 'success');
        setTimeout(() => {
          window.location.href = '/dashboard';
        }, 1500);
      } else {
        showMessage(result.error, 'error');
        passwordInput.value = '';
      }
    } catch (error) {
      showMessage('An error occurred. Please try again.', 'error');
    } finally {
      // Reset button state
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = 'Sign In';
      }
    }
  });
}

function setupRegisterForm(form) {
  // Find inputs by their labels or IDs
  const usernameInput = form.querySelector('input[name="username"]') || form.querySelector('#username');
  const emailInput = form.querySelector('input[name="email"]') || form.querySelector('#email');
  const passwordInput = form.querySelector('input[name="password"]') || form.querySelector('#password');
  const confirmPasswordInput = form.querySelector('input[name="confirm_password"]') || form.querySelector('#confirm_password');
  const submitButton = form.querySelector('button[type="submit"]');
    
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
        
    // Show loading state
    if (submitButton) {
      submitButton.disabled = true;
      const originalText = submitButton.textContent;
      submitButton.textContent = 'Registering...';
    }
        
    try {
      // Check if passwords match
      if (passwordInput && confirmPasswordInput && passwordInput.value !== confirmPasswordInput.value) {
        showMessage('Passwords do not match', 'error');
        return;
      }
      
      const result = await Auth.register(
        usernameInput ? usernameInput.value : '',
        emailInput ? emailInput.value : '',
        passwordInput ? passwordInput.value : ''
      );
            
      if (result.success) {
        showMessage('Registration successful! Redirecting to login...', 'success');
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
      } else {
        showMessage(result.error, 'error');
      }
    } catch (error) {
      showMessage('An error occurred. Please try again.', 'error');
    } finally {
      // Reset button state
      if (submitButton) {
        submitButton.disabled = false;
        submitButton.textContent = 'Register';
      }
    }
  });
}

function showMessage(message, type) {
  let messageElement = document.getElementById('message');
    
  if (!messageElement) {
    // Create message element if it doesn't exist
    messageElement = document.createElement('div');
    messageElement.id = 'message';
    messageElement.style.display = 'none';
    // Add it after the form
    const form = document.querySelector('form');
    if (form) {
      form.parentNode.insertBefore(messageElement, form.nextSibling);
    } else {
      document.body.appendChild(messageElement);
    }
  }
    
  messageElement.textContent = message;
  messageElement.className = `message ${type}`;
  messageElement.style.display = 'block';
    
  // Auto hide after 5 seconds
  setTimeout(() => {
    messageElement.style.display = 'none';
  }, 5000);
}

// Make Auth available globally
window.Auth = Auth;