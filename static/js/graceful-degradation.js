/**
 * Graceful Degradation Module
 * Provides utilities for graceful degradation of UI components and features
 */

const GracefulDegradation = {
  /**
     * Safely execute a function with error handling
     * @param {Function} fn - Function to execute
     * @param {*} fallback - Fallback value to return if function fails
     * @returns {*} Result of function execution or fallback value
     */
  safeExecute(fn, fallback = null) {
    try {
      return fn();
    } catch (error) {
      if (window.ErrorHandler) {
        window.ErrorHandler.logError(error, { operation: 'safeExecute' });
      }
      return fallback;
    }
  },
    
  /**
     * Safely render a React component with fallback
     * @param {Function} componentFn - Function that returns a React component
     * @param {*} fallbackComponent - Fallback component to render if main component fails
     * @returns {*} Rendered component or fallback
     */
  safeRender(componentFn, fallbackComponent = null) {
    try {
      return componentFn();
    } catch (error) {
      if (window.ErrorHandler) {
        window.ErrorHandler.logError(error, { operation: 'safeRender' });
      }
      return fallbackComponent || React.createElement('div', {className: 'error-message p-4 bg-red-100 border border-red-400 text-red-700 rounded'},
        'Failed to render component. Please try again later.'
      );
    }
  },
    
  /**
     * Fallback ToolCard component for when the main component fails
     * @param {string} toolId - ID of the tool
     * @returns {ReactElement} Fallback component
     */
  fallbackToolCard(toolId) {
    return React.createElement('div', {className: 'bg-white rounded-lg shadow-md p-5 border border-gray-200'},
      React.createElement('div', {className: 'text-red-500 mb-3'},
        React.createElement('span', {className: 'bg-red-50 text-red-500 p-3 rounded-lg mr-3 flex-shrink-0'}, '⚠️')
      ),
      React.createElement('h3', {className: 'text-lg font-semibold text-gray-800'}, `Tool (${toolId})`),
      React.createElement('p', {className: 'text-gray-600 text-sm'}, 'This tool is temporarily unavailable.')
    );
  },
    
  /**
     * Fallback search component for when the main search fails
     * @returns {ReactElement} Fallback component
     */
  fallbackSearchComponent() {
    return React.createElement('div', {className: 'relative w-full sm:w-64'},
      React.createElement('input', {
        type: 'search',
        placeholder: 'Search tools...',
        className: 'w-full pl-4 pr-4 py-2 border rounded-lg focus:ring focus:ring-red-200 focus:border-red-500 transition-colors'
      })
    );
  },
    
  /**
     * Check if a feature is available
     * @param {string} featureName - Name of the feature to check
     * @returns {boolean} True if feature is available, false otherwise
     */
  isFeatureAvailable(featureName) {
    // In a real implementation, this would check feature flags or capabilities
    // For now, we'll assume all features are available unless we know otherwise
    const unavailableFeatures = [];
    return !unavailableFeatures.includes(featureName);
  },
    
  /**
     * Provide a fallback UI for unavailable features
     * @param {string} featureName - Name of the unavailable feature
     * @param {string} message - Message to display to user
     * @returns {ReactElement} Fallback component
     */
  featureFallback(featureName, message = 'This feature is temporarily unavailable.') {
    return React.createElement('div', {className: 'feature-unavailable p-4 bg-yellow-50 border border-yellow-200 rounded'},
      React.createElement('div', {className: 'flex items-center'},
        React.createElement('span', {className: 'text-yellow-500 mr-2'}, '⚠️'),
        React.createElement('span', {className: 'font-medium text-yellow-800'}, featureName + ' Unavailable')
      ),
      React.createElement('p', {className: 'mt-2 text-yellow-700 text-sm'}, message)
    );
  },
    
  /**
     * Handle network degradation gracefully
     * @param {Function} onlineFn - Function to execute when online
     * @param {Function} offlineFn - Function to execute when offline
     * @returns {*} Result of appropriate function
     */
  handleNetworkDegradation(onlineFn, offlineFn) {
    if (navigator.onLine) {
      return this.safeExecute(onlineFn);
    } else {
      if (window.ErrorHandler) {
        window.ErrorHandler.showErrorNotification('You are currently offline. Some features may be limited.', { 
          type: 'warning',
          duration: 0 // Don't auto-hide
        });
      }
      return this.safeExecute(offlineFn);
    }
  }
};

// Make available globally
window.GracefulDegradation = GracefulDegradation;

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
  module.exports = GracefulDegradation;
}