/**
 * Centralized Error Handling & Recovery System
 * Provides retry logic, timeout management, and graceful degradation
 */

class PDFErrorHandler {
  constructor() {
    this.retryConfig = {
      maxRetries: 3,
      initialDelay: 1000, // ms
      maxDelay: 30000, // ms
      backoffMultiplier: 2
    };
    
    this.errorLog = [];
    this.maxLogSize = 100;
    
    this.errorHandlers = {
      'NETWORK_ERROR': this.handleNetworkError.bind(this),
      'TIMEOUT_ERROR': this.handleTimeoutError.bind(this),
      'VALIDATION_ERROR': this.handleValidationError.bind(this),
      'PROCESSING_ERROR': this.handleProcessingError.bind(this),
      'STORAGE_ERROR': this.handleStorageError.bind(this),
      'AUTHENTICATION_ERROR': this.handleAuthError.bind(this),
      'UNKNOWN_ERROR': this.handleUnknownError.bind(this)
    };
  }

  /**
   * Classify error type
   */
  classifyError(error) {
    if (!error) return 'UNKNOWN_ERROR';
    
    const message = (error.message || error.toString()).toLowerCase();
    const status = error.status || 0;

    // Network errors
    if (message.includes('network') || message.includes('fetch') || status === 0) {
      return 'NETWORK_ERROR';
    }

    // Timeout errors
    if (message.includes('timeout') || message.includes('abort')) {
      return 'TIMEOUT_ERROR';
    }

    // Validation errors
    if (status === 400 || message.includes('invalid') || message.includes('validation')) {
      return 'VALIDATION_ERROR';
    }

    // Authentication errors
    if (status === 401 || status === 403 || message.includes('unauthorized') || message.includes('forbidden')) {
      return 'AUTHENTICATION_ERROR';
    }

    // Processing errors
    if (status === 500 || status === 502 || status === 503 || message.includes('processing')) {
      return 'PROCESSING_ERROR';
    }

    // Storage errors
    if (message.includes('storage') || message.includes('quota')) {
      return 'STORAGE_ERROR';
    }

    return 'UNKNOWN_ERROR';
  }

  /**
   * Handle errors with automatic recovery attempts
   */
  async handleErrorWithRetry(operation, context = {}) {
    let lastError;
    let delay = this.retryConfig.initialDelay;

    for (let attempt = 1; attempt <= this.retryConfig.maxRetries; attempt++) {
      try {
        console.log(`Attempt ${attempt}/${this.retryConfig.maxRetries} for ${operation.name}`);
        return await operation();
      } catch (error) {
        lastError = error;
        const errorType = this.classifyError(error);
        
        this.logError({
          operation: operation.name,
          attempt: attempt,
          errorType: errorType,
          message: error.message,
          timestamp: new Date(),
          context: context
        });

        // Don't retry validation or auth errors
        if (errorType === 'VALIDATION_ERROR' || errorType === 'AUTHENTICATION_ERROR') {
          throw error;
        }

        // Don't retry on last attempt
        if (attempt === this.retryConfig.maxRetries) {
          throw error;
        }

        // Wait before retry with exponential backoff
        console.warn(`Operation failed, retrying in ${delay}ms...`, error);
        await this.sleep(delay);
        delay = Math.min(delay * this.retryConfig.backoffMultiplier, this.retryConfig.maxDelay);
      }
    }

    throw lastError;
  }

  /**
   * Log error for debugging
   */
  logError(errorInfo) {
    this.errorLog.push(errorInfo);
    
    // Keep log size manageable
    if (this.errorLog.length > this.maxLogSize) {
      this.errorLog.shift();
    }

    console.error(`[${errorInfo.errorType}]`, errorInfo);
  }

  /**
   * Get error log
   */
  getErrorLog(limit = 10) {
    return this.errorLog.slice(-limit);
  }

  /**
   * Clear error log
   */
  clearErrorLog() {
    this.errorLog = [];
  }

  /**
   * Handle network errors
   */
  async handleNetworkError(error, context = {}) {
    const message = `🌐 Network connection lost. Please check your internet and try again.`;
    console.error(message, error);
    
    // Try to retry the operation
    if (context.retryable !== false) {
      App.showToast(`${message} Retrying...`, 'warning');
      return { retry: true, delay: 2000 };
    }
    
    App.showToast(message, 'error');
    return { retry: false, fatal: true };
  }

  /**
   * Handle timeout errors
   */
  async handleTimeoutError(error, context = {}) {
    const message = `⏱️ Operation timed out. The server may be busy. Try again in a moment.`;
    console.error(message, error);
    
    App.showToast(message, 'warning');
    return { retry: true, delay: 3000 };
  }

  /**
   * Handle validation errors
   */
  async handleValidationError(error, context = {}) {
    const message = `❌ Invalid input: ${error.message}`;
    console.error(message, error);
    
    App.showToast(message, 'error');
    return { retry: false, fatal: true };
  }

  /**
   * Handle processing errors
   */
  async handleProcessingError(error, context = {}) {
    const message = `⚠️ Processing failed. The server encountered an error. Try again shortly.`;
    console.error(message, error);
    
    App.showToast(message, 'warning');
    return { retry: true, delay: 5000 };
  }

  /**
   * Handle storage errors
   */
  async handleStorageError(error, context = {}) {
    const message = `💾 Storage quota exceeded or file too large. Please try a smaller file.`;
    console.error(message, error);
    
    App.showToast(message, 'error');
    return { retry: false, fatal: true };
  }

  /**
   * Handle authentication errors
   */
  async handleAuthError(error, context = {}) {
    const message = `🔐 Authentication failed. Please log in again.`;
    console.error(message, error);
    
    App.showToast(message, 'error');
    
    // Redirect to login
    setTimeout(() => {
      window.location.href = '/login';
    }, 2000);
    
    return { retry: false, fatal: true, redirect: '/login' };
  }

  /**
   * Handle unknown errors
   */
  async handleUnknownError(error, context = {}) {
    const message = `❓ An unexpected error occurred. Please try again.`;
    console.error(message, error);
    
    App.showToast(message, 'error');
    return { retry: false, fatal: false };
  }

  /**
   * Process error with appropriate handler
   */
  async processError(error, context = {}) {
    const errorType = this.classifyError(error);
    const handler = this.errorHandlers[errorType] || this.errorHandlers['UNKNOWN_ERROR'];
    
    return await handler(error, context);
  }

  /**
   * Sleep utility
   */
  sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
  }

  /**
   * Validate file before processing
   */
  validateFile(file, options = {}) {
    const errors = [];

    // Check file exists
    if (!file) {
      errors.push('No file selected');
      return errors;
    }

    // Check file size
    const maxSize = options.maxSize || 500 * 1024 * 1024; // 500MB default
    if (file.size > maxSize) {
      errors.push(`File too large. Maximum: ${this.formatBytes(maxSize)}, Got: ${this.formatBytes(file.size)}`);
    }

    // Check file type
    if (options.allowedTypes) {
      if (!options.allowedTypes.includes(file.type)) {
        errors.push(`Invalid file type. Allowed: ${options.allowedTypes.join(', ')}`);
      }
    }

    // Check file name
    if (!file.name) {
      errors.push('Invalid filename');
    }

    return errors;
  }

  /**
   * Format bytes to human readable
   */
  formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round(bytes / Math.pow(k, i) * 100) / 100 + ' ' + sizes[i];
  }

  /**
   * Validate operation parameters
   */
  validateParams(params, schema) {
    const errors = [];

    for (const [key, rule] of Object.entries(schema)) {
      const value = params[key];

      // Required check
      if (rule.required && (value === undefined || value === null || value === '')) {
        errors.push(`${key} is required`);
        continue;
      }

      if (value === undefined || value === null) continue;

      // Type check
      if (rule.type && typeof value !== rule.type) {
        errors.push(`${key} must be ${rule.type}, got ${typeof value}`);
      }

      // Min/Max for numbers
      if (rule.min !== undefined && typeof value === 'number' && value < rule.min) {
        errors.push(`${key} must be >= ${rule.min}`);
      }

      if (rule.max !== undefined && typeof value === 'number' && value > rule.max) {
        errors.push(`${key} must be <= ${rule.max}`);
      }

      // Pattern (regex)
      if (rule.pattern && !rule.pattern.test(value)) {
        errors.push(`${key} has invalid format`);
      }

      // Custom validator
      if (rule.validate && !rule.validate(value)) {
        errors.push(rule.message || `${key} validation failed`);
      }
    }

    return errors;
  }
}

// Initialize global error handler
window.PDFErrorHandler = new PDFErrorHandler();

// Global error handler for uncaught errors
window.addEventListener('error', (event) => {
  console.error('Uncaught error:', event.error);
  window.PDFErrorHandler.logError({
    errorType: 'UNCAUGHT_ERROR',
    message: event.error?.message || event.message,
    stack: event.error?.stack,
    timestamp: new Date()
  });
});

// Handle unhandled promise rejections
window.addEventListener('unhandledrejection', (event) => {
  console.error('Unhandled rejection:', event.reason);
  window.PDFErrorHandler.logError({
    errorType: 'UNHANDLED_REJECTION',
    message: event.reason?.message || event.reason,
    timestamp: new Date()
  });
});
