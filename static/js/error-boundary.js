/**
 * Error Boundary Component
 * Catches JavaScript errors in React components and displays a fallback UI
 */

class ErrorBoundary extends React.Component {
    constructor(props) {
        super(props);
        this.state = { 
            hasError: false, 
            error: null, 
            errorInfo: null,
            correlationId: null
        };
    }
    
    static getDerivedStateFromError(error) {
        // Update state so the next render will show the fallback UI
        return { hasError: true };
    }
    
    componentDidCatch(error, errorInfo) {
        // Log the error to an error reporting service
        console.error('ErrorBoundary caught an error:', error, errorInfo);
        
        // Generate a correlation ID for tracking
        const correlationId = 'err_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9);
        
        // Update state with error details
        this.setState({
            error: error,
            errorInfo: errorInfo,
            correlationId: correlationId
        });
        
        // Log error with context
        if (window.ErrorHandler) {
            window.ErrorHandler.logError(error, {
                componentStack: errorInfo.componentStack,
                correlationId: correlationId,
                boundary: 'ErrorBoundary'
            });
        }
    }
    
    handleRetry = () => {
        // Reset error state to retry rendering
        this.setState({
            hasError: false,
            error: null,
            errorInfo: null,
            correlationId: null
        });
    };
    
    render() {
        if (this.state.hasError) {
            // Render fallback UI
            return (
                <div className="error-boundary p-6 bg-red-50 border border-red-200 rounded-lg max-w-2xl mx-auto my-8">
                    <div className="flex items-start">
                        <div className="flex-shrink-0">
                            <svg className="h-6 w-6 text-red-400" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                            </svg>
                        </div>
                        <div className="ml-4">
                            <h3 className="text-lg font-medium text-red-800">Something went wrong</h3>
                            <div className="mt-2 text-sm text-red-700">
                                <p>An unexpected error occurred while rendering this component.</p>
                                {this.state.correlationId && (
                                    <p className="mt-2">Error ID: {this.state.correlationId}</p>
                                )}
                                {this.props.errorMessage && (
                                    <p className="mt-2">{this.props.errorMessage}</p>
                                )}
                            </div>
                            <div className="mt-4">
                                <button
                                    type="button"
                                    onClick={this.handleRetry}
                                    className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md shadow-sm text-white bg-red-600 hover:bg-red-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
                                >
                                    Try Again
                                </button>
                                {this.props.onRetry && (
                                    <button
                                        type="button"
                                        onClick={this.props.onRetry}
                                        className="ml-2 inline-flex items-center px-4 py-2 border border-gray-300 text-sm font-medium rounded-md shadow-sm text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500"
                                    >
                                        Alternative Action
                                    </button>
                                )}
                            </div>
                            {this.props.showDetails && this.state.error && (
                                <details className="mt-4">
                                    <summary className="text-sm font-medium text-red-800 cursor-pointer">Error Details</summary>
                                    <div className="mt-2 text-xs text-red-700">
                                        <pre>{this.state.error.toString()}</pre>
                                        {this.state.errorInfo && (
                                            <pre className="mt-2">{this.state.errorInfo.componentStack}</pre>
                                        )}
                                    </div>
                                </details>
                            )}
                        </div>
                    </div>
                </div>
            );
        }
        
        // Render children normally
        return this.props.children;
    }
}

// Export for module systems
if (typeof module !== 'undefined' && module.exports) {
    module.exports = ErrorBoundary;
}

// Make available globally
window.ErrorBoundary = ErrorBoundary;