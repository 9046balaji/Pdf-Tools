// Simplified CSRF Protection for PDF Tool

function getCSRFToken() {
  const metaTag = document.querySelector('meta[name="csrf-token"]');
  if (metaTag) {
    return metaTag.getAttribute('content');
  }
    
  const hiddenInput = document.querySelector('input[name="csrf_token"]');
  if (hiddenInput) {
    return hiddenInput.value;
  }
    
  return null;
}

async function fetchCSRFToken() {
  try {
    const response = await fetch('/get-csrf-token');
    
    // Use safe JSON handler
    try {
      const data = await ErrorHandler.safeJsonResponse(response, 'fetchCSRFToken');
      return data.csrf_token;
    } catch (parseError) {
      console.warn('Failed to parse CSRF token response:', parseError);
      return null;
    }
  } catch (error) {
    console.warn('Error fetching CSRF token:', error);
    return null;
  }
}

async function ensureCSRFToken() {
  let token = getCSRFToken();
  if (!token) {
    token = await fetchCSRFToken();
  }
  return token;
}

// Add CSRF token to form submissions
document.addEventListener('submit', function(e) {
  if (!e.target.method || e.target.method.toLowerCase() !== 'post') {
    return;
  }
    
  const csrfToken = getCSRFToken();
  if (!csrfToken) return;
    
  let hasCSRFField = false;
  for (const element of e.target.elements) {
    if (element.name === 'csrf_token') {
      element.value = csrfToken;
      hasCSRFField = true;
      break;
    }
  }
    
  if (!hasCSRFField) {
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = 'csrf_token';
    input.value = csrfToken;
    e.target.appendChild(input);
  }
});

// Add CSRF token to fetch requests
const originalFetch = window.fetch;
window.fetch = async function(url, options = {}) {
  const newOptions = { ...options };
  const method = (options.method || 'GET').toUpperCase();
    
  // Only add CSRF protection for state-changing requests
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    // Special handling for API endpoints
    const isApiEndpoint = url.includes('/api/') || url.includes('/process');
        
    // Check if CSRF is enabled by looking for the meta tag
    const csrfMetaTag = document.querySelector('meta[name="csrf-token"]');
        
    // Only proceed with CSRF if it's enabled (meta tag exists) or for API endpoints
    if (csrfMetaTag || isApiEndpoint) {
      const csrfToken = await ensureCSRFToken();
            
      if (csrfToken) {
        newOptions.headers = newOptions.headers || {};
                
        // Add CSRF token to headers
        newOptions.headers['X-CSRFToken'] = csrfToken;
                
        // For form data, also add as form field
        if (options.body instanceof FormData) {
          if (!options.body.has('csrf_token')) {
            options.body.append('csrf_token', csrfToken);
          }
        }
        // For JSON requests, add to body if it's a plain object
        else if (options.body && typeof options.body === 'object' && !(options.body instanceof Blob)) {
          try {
            // If it's a JSON string, parse it, add token, and re-stringify
            if (typeof options.body === 'string' && newOptions.headers['Content-Type'] === 'application/json') {
              const parsedBody = JSON.parse(options.body);
              parsedBody.csrf_token = csrfToken;
              newOptions.body = JSON.stringify(parsedBody);
            }
            // If it's a plain object, add the token directly
            else if (typeof options.body === 'object' && options.body.constructor === Object) {
              options.body.csrf_token = csrfToken;
            }
          } catch (e) {
            // If parsing fails, just add to headers
            console.debug('Could not parse body to add CSRF token, using header only');
          }
        }
      } else if (isApiEndpoint) {
        console.warn('CSRF token could not be obtained for API endpoint, request may fail if CSRF protection is enabled');
      }
    }
  }
    
  return originalFetch(url, newOptions);
};

console.log('CSRF protection initialized');