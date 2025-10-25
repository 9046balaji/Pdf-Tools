/**
 * Error Handler Module
 * Provides comprehensive error handling utilities for the application
 */

// Enhanced error handling utilities
const ErrorHandler = {
  // Error categories for better user messaging
  ERROR_CATEGORIES: {
    NETWORK: 'network',
    VALIDATION: 'validation',
    AUTHENTICATION: 'authentication',
    SERVER: 'server',
    FILE: 'file',
    TIMEOUT: 'timeout',
    UNKNOWN: 'unknown'
  },
    
  // User-friendly error messages
  getUserFriendlyMessage(error, category) {
    const messages = {
      [this.ERROR_CATEGORIES.NETWORK]: 'Network connection failed. Please check your internet connection and try again.',
      [this.ERROR_CATEGORIES.VALIDATION]: 'Invalid input. Please check your entries and try again.',
      [this.ERROR_CATEGORIES.AUTHENTICATION]: 'Authentication failed. Please check your credentials and try again.',
      [this.ERROR_CATEGORIES.SERVER]: 'Server error occurred. Please try again later.',
      [this.ERROR_CATEGORIES.FILE]: 'File processing error. Please check your file and try again.',
      [this.ERROR_CATEGORIES.TIMEOUT]: 'Request timed out. Please try again.',
      [this.ERROR_CATEGORIES.UNKNOWN]: 'An unexpected error occurred. Please try again.'
    };
        
    // Try to extract specific error message from response
    if (error && error.message) {
      // Check for specific error patterns
      if (error.message.includes('NetworkError') || error.message.includes('Failed to fetch')) {
        return messages[this.ERROR_CATEGORIES.NETWORK];
      }
      if (error.message.includes('timeout') || error.message.includes('Timeout')) {
        return messages[this.ERROR_CATEGORIES.TIMEOUT];
      }
      if (error.message.includes('401') || error.message.includes('Unauthorized')) {
        return messages[this.ERROR_CATEGORIES.AUTHENTICATION];
      }
      if (error.message.includes('400') || error.message.includes('Bad Request')) {
        return messages[this.ERROR_CATEGORIES.VALIDATION];
      }
      if (error.message.includes('500') || error.message.includes('Internal Server Error')) {
        return messages[this.ERROR_CATEGORIES.SERVER];
      }
            
      // Return the actual error message if it's user-friendly
      if (!error.message.includes('Error:') && error.message.length < 100) {
        return error.message;
      }
    }
        
    // Return category-specific message or default
    return messages[category] || messages[this.ERROR_CATEGORIES.UNKNOWN];
  },
    
  // Categorize error based on its properties
  categorizeError(error) {
    if (!error) return this.ERROR_CATEGORIES.UNKNOWN;
        
    // Network errors
    if (error instanceof TypeError && 
            (error.message.includes('NetworkError') || error.message.includes('Failed to fetch'))) {
      return this.ERROR_CATEGORIES.NETWORK;
    }
        
    // Timeout errors
    if (error.name === 'TimeoutError' || error.message.includes('timeout')) {
      return this.ERROR_CATEGORIES.TIMEOUT;
    }
        
    // HTTP status codes
    if (error.status) {
      if (error.status === 400) return this.ERROR_CATEGORIES.VALIDATION;
      if (error.status === 401 || error.status === 403) return this.ERROR_CATEGORIES.AUTHENTICATION;
      if (error.status >= 500) return this.ERROR_CATEGORIES.SERVER;
    }
        
    // File-related errors
    if (error.message && 
            (error.message.includes('file') || error.message.includes('File') || error.message.includes('PDF'))) {
      return this.ERROR_CATEGORIES.FILE;
    }
        
    return this.ERROR_CATEGORIES.UNKNOWN;
  },
    
  // Log error with context
  logError(error, context = {}) {
    console.error('Application Error:', {
      message: error.message || error,
      stack: error.stack,
      context: context,
      timestamp: new Date().toISOString(),
      url: window.location.href,
      userAgent: navigator.userAgent
    });
  },
    
  // Show error notification to user
  showErrorNotification(message, options = {}) {
    // Remove any existing notifications
    const existing = document.querySelector('.error-notification');
    if (existing) {
      existing.remove();
    }
        
    // Create notification element
    const notification = document.createElement('div');
    notification.className = `error-notification fixed top-4 right-4 p-4 rounded-lg shadow-lg z-50 max-w-md ${
      options.type === 'success' ? 'bg-green-500 text-white' :
        options.type === 'warning' ? 'bg-yellow-500 text-white' :
          options.type === 'info' ? 'bg-blue-500 text-white' :
            'bg-red-500 text-white'
    }`;
    notification.innerHTML = `
            <div class="flex items-start">
                <div class="flex-1">
                    <p class="font-medium">${message}</p>
                    ${options.details ? `<p class="text-sm opacity-90 mt-1">${options.details}</p>` : ''}
                </div>
                <button class="ml-2 text-white hover:text-gray-200" onclick="this.parentElement.parentElement.remove()">
                    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor">
                        <line x1="18" y1="6" x2="6" y2="18"></line>
                        <line x1="6" y1="6" x2="18" y2="18"></line>
                    </svg>
                </button>
            </div>
        `;
        
    // Add to document
    document.body.appendChild(notification);
        
    // Auto-remove after delay
    if (options.duration !== 0) {
      setTimeout(() => {
        if (notification.parentElement) {
          notification.remove();
        }
      }, options.duration || 5000);
    }
  },

  // Safe JSON response handler - prevents HTML/error page parsing
  async safeJsonResponse(response, context = 'API call') {
    // Check content-type header FIRST - should be JSON regardless of status
    const contentType = response.headers.get('content-type');
    const isJson = contentType && contentType.includes('application/json');

    if (!isJson) {
      const error = new Error(`Expected JSON response for ${context}, got ${contentType || 'unknown content-type'}`);
      error.status = response.status;
      error.statusText = response.statusText;
      throw error;
    }

    // Try to parse JSON
    try {
      const data = await response.json();
      
      // If status is not ok and we got JSON, check if it's an error response
      if (!response.ok) {
        const error = new Error(data.error || data.message || `HTTP ${response.status}: ${response.statusText}`);
        error.status = response.status;
        error.statusText = response.statusText;
        error.details = data;
        throw error;
      }
      
      // Success - return the JSON data
      return data;
    } catch (parseError) {
      // If it's already one of our errors, re-throw it
      if (parseError.status) throw parseError;
      
      const error = new Error(`Failed to parse JSON response for ${context}: ${parseError.message}`);
      error.status = response.status;
      error.parseError = parseError;
      throw error;
    }
  }
};

// Enhanced retry utility
const RetryHandler = {
  // Default retry configuration
  DEFAULT_CONFIG: {
    maxRetries: 3,
    retryDelay: 1000, // 1 second
    exponentialBackoff: true,
    maxDelay: 30000 // 30 seconds
  },
    
  // Execute function with retry logic
  async executeWithRetry(fn, config = {}) {
    const retryConfig = { ...this.DEFAULT_CONFIG, ...config };
    let lastError;
        
    for (let attempt = 0; attempt <= retryConfig.maxRetries; attempt++) {
      try {
        const result = await fn();
        return result;
      } catch (error) {
        lastError = error;
                
        // Don't retry on certain errors
        if (this.shouldNotRetry(error)) {
          throw error;
        }
                
        // If this was the last attempt, throw the error
        if (attempt === retryConfig.maxRetries) {
          throw error;
        }
                
        // Calculate delay
        let delay = retryConfig.retryDelay;
        if (retryConfig.exponentialBackoff) {
          delay = Math.min(delay * Math.pow(2, attempt), retryConfig.maxDelay);
        }
                
        // Wait before retrying
        await new Promise(resolve => setTimeout(resolve, delay));
      }
    }
        
    throw lastError;
  },
    
  // Determine if we should not retry based on error
  shouldNotRetry(error) {
    // Don't retry on client errors (4xx) except for specific ones
    if (error.status && error.status >= 400 && error.status < 500) {
      // Allow retry on 408 (Request Timeout) and 429 (Too Many Requests)
      if (error.status === 408 || error.status === 429) {
        return false;
      }
      return true;
    }
        
    // Don't retry on validation errors
    if (error.message && 
            (error.message.includes('validation') || error.message.includes('Validation'))) {
      return true;
    }
        
    // Don't retry on authentication errors (they won't magically work on retry)
    if (error.status === 401 || error.status === 403) {
      return true;
    }
        
    return false;
  }
};

// Make utilities available globally
window.ErrorHandler = ErrorHandler;
window.RetryHandler = RetryHandler;

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { ErrorHandler, RetryHandler };
}