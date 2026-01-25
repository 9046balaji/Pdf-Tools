/**
 * Main JavaScript file for PDF Tool application
 * Handles navigation, modals, and core functionality
 */

// Global application state
const App = {
  state: {
    currentUser: null,
    isAuthenticated: false,
    selectedFiles: new Map(),
    currentTool: null
  },
    
  // Initialize the application
  init() {
    this.setupNavigation();
    this.setupModals();
    this.setupFileUpload();
    this.checkAuthStatus();
    this.setupEventListeners();
    console.log('PDF Tool application initialized');
  },
    
  // Setup navigation functionality
  setupNavigation() {
    const navToggle = document.getElementById('nav-toggle');
    const navMenu = document.getElementById('nav-menu');
        
    if (navToggle && navMenu) {
      navToggle.addEventListener('click', () => {
        navMenu.classList.toggle('active');
                
        // Update ARIA attributes
        const isOpen = navMenu.classList.contains('active');
        navToggle.setAttribute('aria-expanded', isOpen);
                
        // Change icon
        const icon = navToggle.querySelector('i');
        if (icon) {
          icon.className = isOpen ? 'ri-close-line' : 'ri-menu-line';
        }
      });
            
      // Close menu when clicking outside
      document.addEventListener('click', (e) => {
        if (!navMenu.contains(e.target) && !navToggle.contains(e.target)) {
          navMenu.classList.remove('active');
          navToggle.setAttribute('aria-expanded', 'false');
          const icon = navToggle.querySelector('i');
          if (icon) icon.className = 'ri-menu-line';
        }
      });
    }
  },
    
  // Setup modal functionality
  setupModals() {
    const modal = document.getElementById('pdf-tool-modal');
    const modalClose = document.getElementById('modal-close');
        
    if (modalClose && modal) {
      modalClose.addEventListener('click', () => {
        this.closeModal();
      });
            
      // Close modal when clicking outside
      modal.addEventListener('click', (e) => {
        if (e.target === modal) {
          this.closeModal();
        }
      });
            
      // Close modal with Escape key
      document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape' && modal.classList.contains('active')) {
          this.closeModal();
        }
      });
    }
  },
    
  // Setup file upload functionality
  setupFileUpload() {
    // This will be enhanced by pdf-tools.js
    console.log('File upload setup initialized');
  },
    
  // Check authentication status
  async checkAuthStatus() {
    try {
      const response = await fetch('/api/auth/status', {
        method: 'GET',
        credentials: 'include',
        headers: {
          'Accept': 'application/json'
        }
      });
      
      // Use safe JSON handler - should handle both 200 and error responses
      try {
        const data = await ErrorHandler.safeJsonResponse(response, 'checkAuthStatus');
        
        // Check authenticated flag from response
        if (data.authenticated) {
          this.state.isAuthenticated = true;
          this.state.currentUser = data.user;
          console.log('✓ User authenticated:', data.user);
        } else {
          this.state.isAuthenticated = false;
          this.state.currentUser = null;
          console.log('✓ User not authenticated');
        }
        
        this.updateAuthUI();
      } catch (parseError) {
        console.warn('Failed to parse auth status response:', parseError);
        // If response parsing fails, assume not authenticated
        this.state.isAuthenticated = false;
        this.state.currentUser = null;
        this.updateAuthUI();
      }
    } catch (error) {
      console.warn('Could not check auth status:', error);
      // On error, still update UI to show login state
      this.state.isAuthenticated = false;
      this.state.currentUser = null;
      this.updateAuthUI();
    }
  },
    
  // Update authentication UI
  updateAuthUI() {
    const authContainer = document.getElementById('nav-auth');
    if (!authContainer) return;
        
    if (this.state.isAuthenticated && this.state.currentUser) {
      // Add profile photo icon/default avatar
      const profileIcon = this.state.currentUser.profile_photo ? 
        `<img src="${this.state.currentUser.profile_photo}" alt="Profile" class="nav__user-avatar">` :
        '<div class="nav__user-avatar nav__user-avatar--default"></div>';
      
      authContainer.innerHTML = `
                <div class="nav__user-dropdown" id="user-dropdown">
                    <span class="nav__user" id="user-toggle">
                        ${profileIcon}
                        <span class="nav__user-name">${this.state.currentUser.username}</span>
                        <i class="ri-arrow-down-s-line"></i>
                    </span>
                    <div class="nav__dropdown-menu" id="user-dropdown-menu">
                        <a href="/profile" class="nav__dropdown-item">
                            <i class="ri-user-line"></i>
                            Profile
                        </a>
                        <a href="/profile/settings" class="nav__dropdown-item">
                            <i class="ri-settings-line"></i>
                            Settings
                        </a>
                        <button class="nav__dropdown-item" onclick="App.logout()">
                            <i class="ri-logout-line"></i>
                            Logout
                        </button>
                    </div>
                </div>
            `;
      
      // Attach event listeners directly without timeout
      this.attachDropdownEventListeners();
    } else {
      authContainer.innerHTML = `
                <a href="/login" class="nav__link">Login</a>
                <a href="/register" class="btn btn--primary btn--sm">Register</a>
            `;
    }
  },
  
  // Separate function to attach dropdown event listeners
  attachDropdownEventListeners() {
    const dropdown = document.getElementById('user-dropdown');
    const toggle = document.getElementById('user-toggle');
    const menu = document.getElementById('user-dropdown-menu');
    
    // If any elements are missing, exit early
    if (!dropdown || !toggle || !menu) {
      return;
    }
    
    let closeTimer = null;
    
    // Toggle dropdown visibility
    function toggleDropdown(e) {
      e.stopPropagation();
      const isVisible = menu.classList.contains('show');
      if (isVisible) {
        closeDropdownImmediately();
      } else {
        openDropdown();
      }
    }
    
    // Close dropdown immediately
    function closeDropdownImmediately() {
      clearTimeout(closeTimer);
      menu.classList.remove('show');
    }
    
    // Close dropdown with delay
    function scheduleDropdownClose() {
      clearTimeout(closeTimer);
      closeTimer = setTimeout(() => {
        menu.classList.remove('show');
      }, 150); // 150ms delay to allow mouse to reach menu
    }
    
    // Open dropdown
    function openDropdown() {
      clearTimeout(closeTimer);
      menu.classList.add('show');
    }
    
    // Event listeners for toggle
    toggle.addEventListener('click', toggleDropdown);
    
    // Hover events for desktop - only on the dropdown container
    dropdown.addEventListener('mouseenter', openDropdown);
    dropdown.addEventListener('mouseleave', scheduleDropdownClose);
    
    // Prevent closing when hovering over the menu itself
    menu.addEventListener('mouseenter', () => {
      clearTimeout(closeTimer);
      menu.classList.add('show');
    });
    
    menu.addEventListener('mouseleave', scheduleDropdownClose);
    
    // Click events for menu items
    const dropdownItems = menu.querySelectorAll('.nav__dropdown-item');
    dropdownItems.forEach(item => {
      item.addEventListener('click', function(e) {
        e.stopPropagation();
        // For navigation links, don't close immediately to allow navigation
        if (this.tagName === 'A') {
          // Keep menu open for navigation
        } else {
          // For buttons (logout), close immediately
          closeDropdownImmediately();
        }
      });
    });
    
    // Close dropdown when clicking elsewhere (but not on dropdown items)
    document.addEventListener('click', function(e) {
      // Check if click is outside the dropdown
      if (!dropdown.contains(e.target)) {
        closeDropdownImmediately();
      }
    });
  },
    
  // Setup global event listeners
  setupEventListeners() {
    // Handle tool card clicks
    document.querySelectorAll('.feature__card').forEach(card => {
      const toolButton = card.querySelector('.btn');
      if (toolButton) {
        toolButton.addEventListener('click', (e) => {
          e.preventDefault();
          const tool = card.dataset.tool;
          if (tool) {
            this.openTool(tool);
          }
        });
      }
    });
    
    // Close dropdowns when clicking elsewhere on the page
    document.addEventListener('click', (e) => {
      // Only close dropdowns if the click is not on a dropdown element
      if (!e.target.closest('.nav__user-dropdown')) {
        const dropdowns = document.querySelectorAll('.nav__dropdown-menu');
        dropdowns.forEach(menu => {
          menu.classList.remove('show');
        });
      }
    });
  },
    
  // Open a PDF tool modal
  openTool(toolName) {
    const modal = document.getElementById('pdf-tool-modal');
    const modalTitle = document.getElementById('modal-title');
    const modalBody = document.getElementById('modal-body');
        
    if (!modal || !modalTitle || !modalBody) return;
    
    // CRITICAL: Clear files and reset state when switching tools
    // This prevents state from previous tool operations from affecting new tool
    console.log(`Opening tool: ${toolName} - clearing previous file state`);
    if (window.PDFTools) {
      window.PDFTools.files.clear();
      console.log(`✓ Cleared PDFTools.files (was ${window.PDFTools.files.size} files)`);
    }
        
    this.state.currentTool = toolName;
        
    // Set modal title
    const toolTitles = {
      merge: 'Merge PDFs',
      split: 'Split PDF',
      compress: 'Compress PDF',
      extract: 'Extract Text',
      rotate: 'Rotate Pages',
      convert: 'Convert Format',
      watermark: 'Add Watermark',
      protect: 'Protect PDF',
      sign: 'Sign PDF'
    };
        
    modalTitle.textContent = toolTitles[toolName] || 'PDF Tool';
        
    // Load tool content
    this.loadToolContent(toolName, modalBody);
    
    // After loading content, reset tool-specific UI state
    setTimeout(() => {
      // Clear file input
      const fileInput = document.getElementById(`${toolName}-file-input`);
      if (fileInput) {
        fileInput.value = '';
        console.log(`✓ Cleared file input for ${toolName}`);
      }
      
      // Disable execute button
      const executeButton = document.getElementById(`${toolName}-execute`);
      if (executeButton) {
        executeButton.disabled = true;
        executeButton.classList.add('disabled');
        console.log(`✓ Disabled execute button for ${toolName}`);
      }
      
      // Remove visual file selection indicators
      const uploadSection = document.getElementById(`${toolName}-upload-section`);
      if (uploadSection) {
        const indicator = uploadSection.querySelector('.file-selection-indicator');
        if (indicator) {
          indicator.remove();
          console.log(`✓ Removed file selection indicator for ${toolName}`);
        }
      }
    }, 50);
        
    // Show modal
    modal.classList.add('active');
    document.body.style.overflow = 'hidden';
  },
    
  // Close modal
  closeModal() {
    const modal = document.getElementById('pdf-tool-modal');
    if (modal) {
      // CRITICAL: Clear files and reset tool initialization state when closing modal
      // This ensures fresh state when reopening any tool
      if (window.PDFTools) {
        console.log(`Closing modal - clearing PDFTools.files (${window.PDFTools.files.size} files)`);
        window.PDFTools.files.clear();
        
        // CRITICAL FIX: Also clear the initializedTools set so event listeners can be reattached
        // when the modal is reopened
        if (window.PDFTools.initializedTools) {
          console.log(`Clearing initializedTools set (${window.PDFTools.initializedTools.size} tools)`);
          window.PDFTools.initializedTools.clear();
        }
      }
      
      modal.classList.remove('active');
      document.body.style.overflow = '';
      this.state.currentTool = null;
    }
  },
    
  // Load tool-specific content
  loadToolContent(toolName, container) {
    const toolContent = {
      merge: this.getMergeToolHTML(),
      split: this.getSplitToolHTML(),
      compress: this.getCompressToolHTML(),
      extract: this.getExtractToolHTML(),
      rotate: this.getRotateToolHTML(),
      convert: this.getConvertToolHTML(),
      watermark: this.getWatermarkToolHTML(),
      protect: this.getProtectToolHTML(),
      unlock: this.getUnlockToolHTML(),
      sign: this.getSignToolHTML(),
      repair: this.getRepairToolHTML(),
      'pdf-to-jpg': this.getPdfToJpgToolHTML(),
      'word-to-pdf': this.getWordToPdfToolHTML(),
      'powerpoint-to-pdf': this.getPowerpointToPdfToolHTML(),
      'excel-to-pdf': this.getExcelToPdfToolHTML(),
      'html-to-pdf': this.getHtmlToPdfToolHTML(),
      'pdf-to-powerpoint': this.getPdfToPowerpointToolHTML()
    };
        
    container.innerHTML = toolContent[toolName] || '<p>Tool not available</p>';
        
    // Initialize tool-specific functionality
    if (window.PDFTools && window.PDFTools.initTool) {
      window.PDFTools.initTool(toolName);
    }
  },
  
  // Get watermark tool HTML
  getWatermarkToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Add text or image watermarks to your PDF files.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="watermark-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="watermark-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="watermark-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="watermark-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="watermark-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="watermark-file-input" class="upload-file-input" accept=".pdf" data-feature="watermark">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="watermark-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="watermark-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="watermark-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="watermark-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="watermark-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="watermark-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="watermark-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="watermark-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="watermark-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="watermark-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="watermark-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="watermark-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Watermark Type</label>
                    <select class="form__select" id="watermark-type">
                        <option value="text">Text Watermark</option>
                    </select>
                </div>
                
                <div class="form__group" id="text-watermark-group">
                    <label class="form__label">Watermark Text</label>
                    <input type="text" class="form__input" id="watermark-text" placeholder="Enter watermark text">
                </div>
                
                <div class="form__group">
                    <label class="form__label">Watermark Opacity</label>
                    <input type="number" class="form__input" id="watermark-opacity" placeholder="0.3" value="0.3" min="0" max="1" step="0.1">
                    <small style="color: #666;">Values between 0 (transparent) and 1 (opaque)</small>
                </div>
                
                <div class="form__group">
                    <label class="form__label">Font Size</label>
                    <input type="number" class="form__input" id="watermark-font-size" placeholder="36" value="36" min="10" max="100">
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="watermark-execute" disabled>
                        <i class="ri-water-flash-line"></i>
                        Add Watermark
                    </button>
                </div>
            </div>
        `;
  },
  
  // Get protect tool HTML
  getProtectToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Add password protection to your PDF files.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="protect-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="protect-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="protect-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="protect-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="protect-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="protect-file-input" class="upload-file-input" accept=".pdf" data-feature="protect">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="protect-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="protect-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="protect-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="protect-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="protect-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="protect-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="protect-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="protect-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="protect-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="protect-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="protect-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="protect-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">User Password</label>
                    <input type="password" class="form__input" id="user-password" placeholder="Enter password to open PDF">
                    <p class="form__help">Leave blank if you don't want to require a password to open the PDF</p>
                </div>
                
                <div class="form__group">
                    <label class="form__label">Owner Password</label>
                    <input type="password" class="form__input" id="owner-password" placeholder="Enter password for editing">
                    <p class="form__help">Password required to modify the PDF (leave blank for no restrictions)</p>
                </div>
                
                <div class="form__group">
                    <label class="form__label">Permissions</label>
                    <div class="form__checkbox-group">
                        <label class="form__checkbox">
                            <input type="checkbox" id="allow-printing" checked>
                            <span class="form__checkmark"></span>
                            Allow Printing
                        </label>
                        <label class="form__checkbox">
                            <input type="checkbox" id="allow-copying" checked>
                            <span class="form__checkmark"></span>
                            Allow Copying
                        </label>
                        <label class="form__checkbox">
                            <input type="checkbox" id="allow-editing" checked>
                            <span class="form__checkmark"></span>
                            Allow Editing
                        </label>
                    </div>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="protect-execute" disabled>
                        <i class="ri-lock-line"></i>
                        Protect PDF
                    </button>
                </div>
            </div>
        `;
  },
  
  // Get sign tool HTML
  getSignToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Add electronic signatures to your PDF documents.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="sign-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="sign-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="sign-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="sign-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="sign-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="sign-file-input" class="upload-file-input" accept=".pdf" data-feature="sign">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="sign-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="sign-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="sign-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="sign-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="sign-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="sign-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="sign-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="sign-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="sign-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="sign-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="sign-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="sign-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Signature Type</label>
                    <select class="form__select" id="signature-type">
                        <option value="draw">Draw Signature</option>
                        <option value="type">Type Signature</option>
                        <option value="image">Upload Signature Image</option>
                    </select>
                </div>
                
                <div class="form__group" id="draw-signature-group">
                    <label class="form__label">Draw Your Signature</label>
                    <canvas id="signature-pad" class="signature-pad" width="400" height="200"></canvas>
                    <div class="signature-actions">
                        <button type="button" class="btn btn--outline btn--sm" id="clear-signature">Clear</button>
                    </div>
                </div>
                
                <div class="form__group" id="type-signature-group" style="display: none;">
                    <label class="form__label">Type Your Name</label>
                    <input type="text" class="form__input" id="typed-signature" placeholder="Enter your name">
                    <div class="signature-preview" id="typed-signature-preview"></div>
                </div>
                
                <div class="form__group" id="image-signature-group" style="display: none;">
                    <label class="form__label">Upload Signature Image</label>
                    <div class="upload__area" id="signature-image-upload">
                        <i class="ri-image-line upload__icon"></i>
                        <p class="upload__text">Drop an image file here or click to browse</p>
                        <input type="file" class="upload__input" id="signature-image" accept="image/*">
                    </div>
                </div>
                
                <div class="form__group">
                    <label class="form__label">Position</label>
                    <select class="form__select" id="signature-position">
                        <option value="bottom-right">Bottom Right</option>
                        <option value="bottom-left">Bottom Left</option>
                        <option value="top-right">Top Right</option>
                        <option value="top-left">Top Left</option>
                    </select>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="sign-execute" disabled>
                        <i class="ri-edit-line"></i>
                        Sign PDF
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get merge tool HTML
  getMergeToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Select multiple PDF files to merge them into a single document.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="merge-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select Files</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="merge-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="merge-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="merge-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="merge-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF (multiple files)</p>
                        </div>
                        <input type="file" id="merge-file-input" class="upload-file-input" accept=".pdf" data-feature="merge" multiple>
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="merge-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="merge-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="merge-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="merge-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="merge-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="merge-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="merge-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="merge-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="merge-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="merge-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="merge-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="merge-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="merge-execute" disabled>
                        <i class="ri-file-copy-line"></i>
                        Merge PDFs
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get split tool HTML
  getSplitToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Split a PDF file into individual pages or specific ranges.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="split-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="split-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="split-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="split-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="split-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="split-file-input" class="upload-file-input" accept=".pdf" data-feature="split">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="split-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="split-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="split-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="split-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="split-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="split-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="split-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="split-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="split-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="split-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="split-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="split-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Split Method</label>
                    <select class="form__select" id="split-method">
                        <option value="pages">Split into individual pages</option>
                        <option value="ranges">Split by page ranges</option>
                    </select>
                </div>
                
                <div class="form__group" id="page-ranges-group" style="display: none;">
                    <label class="form__label">Page Ranges</label>
                    <input type="text" class="form__input" id="page-ranges" placeholder="e.g., 1-3, 5, 7-9">
                    <p class="form__help">Specify page ranges separated by commas</p>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="split-execute" disabled>
                        <i class="ri-scissors-line"></i>
                        Split PDF
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get compress tool HTML
  getCompressToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Reduce PDF file size while maintaining quality.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="compress-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        
                        <!-- Toggle Buttons for Upload vs Select Mode -->
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="compress-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="compress-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <!-- UPLOAD MODE: Dropzone -->
                    <div class="upload-mode-container" id="compress-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="compress-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">
                                Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span>
                            </p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">
                                Supported formats: PDF
                            </p>
                        </div>
                        <input 
                            type="file" 
                            id="compress-file-input" 
                            class="upload-file-input"
                            accept=".pdf"
                            data-feature="compress"
                        >
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="compress-browse-btn">
                                <i class="ri-folder-open-line"></i> Browse Files
                            </button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="compress-clear-btn">
                                <i class="ri-refresh-line"></i> Clear
                            </button>
                        </div>
                        <div class="upload-progress" id="compress-upload-progress" style="display: none;">
                            <div class="upload-progress__label">
                                <i class="ri-loader-4-line" style="animation: spin 1s linear infinite;"></i>
                                Uploading: <span id="compress-file-name">file.pdf</span>
                            </div>
                            <div class="upload-progress__bar-container">
                                <div class="upload-progress__bar" id="compress-upload-bar" style="width: 0%"></div>
                            </div>
                            <div class="upload-progress__text">
                                <span id="compress-upload-percentage">0</span>% complete
                            </div>
                        </div>
                    </div>

                    <!-- SELECT MODE: Database File Selection -->
                    <div class="select-mode-container" id="compress-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input 
                                    type="text" 
                                    id="compress-file-search" 
                                    class="file-search-input"
                                    placeholder="Search files by name..."
                                >
                            </div>
                            <div class="filter-controls">
                                <select id="compress-source-filter" class="source-filter">
                                    <option value="uploaded">Uploaded Files</option>
                                    <option value="processed">Processed Files</option>
                                    <option value="both">All Files</option>
                                </select>
                            </div>
                            <button type="button" class="refresh-btn" id="compress-refresh-files-btn" title="Refresh file list">
                                <i class="ri-refresh-line"></i> Refresh
                            </button>
                        </div>

                        <div class="database-files-container">
                            <div class="database-files-loading" id="compress-database-files-loading" style="display: none;">
                                <i class="ri-loader-4-line" style="animation: spin 1s linear infinite;"></i>
                                <p>Loading files...</p>
                            </div>
                            <div class="database-files-empty" id="compress-database-files-empty" style="display: none;">
                                <i class="ri-inbox-line"></i>
                                <p>No files found.</p>
                            </div>
                            <div class="database-files-list" id="compress-database-files-list"></div>
                        </div>

                        <div class="selection-actions">
                            <div class="selection-info">
                                <span id="compress-selected-count">0</span> file(s) selected
                            </div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="compress-clear-selection-btn">
                                    <i class="ri-close-line"></i> Clear Selection
                                </button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="compress-use-selected-btn" disabled>
                                    <i class="ri-check-line"></i> Use Selected
                                </button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Compression Level</label>
                    <select class="form__select" id="compression-level">
                        <option value="low">Low (better quality)</option>
                        <option value="medium" selected>Medium (balanced)</option>
                        <option value="high">High (smaller file size)</option>
                    </select>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="compress-execute" disabled>
                        <i class="ri-compasses-2-line"></i>
                        Compress PDF
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get extract tool HTML
  getExtractToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Extract text content from PDF files.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="extract-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="extract-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="extract-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="extract-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="extract-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="extract-file-input" class="upload-file-input" accept=".pdf" data-feature="extract">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="extract-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="extract-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="extract-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="extract-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="extract-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="extract-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="extract-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="extract-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="extract-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="extract-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="extract-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="extract-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="extract-execute" disabled>
                        <i class="ri-text"></i>
                        Extract Text
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get rotate tool HTML
  getRotateToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Rotate PDF pages to correct orientation.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="rotate-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="rotate-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="rotate-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="rotate-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="rotate-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="rotate-file-input" class="upload-file-input" accept=".pdf" data-feature="rotate">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="rotate-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="rotate-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="rotate-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="rotate-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="rotate-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="rotate-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="rotate-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="rotate-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="rotate-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="rotate-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="rotate-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="rotate-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Rotation Angle</label>
                    <select class="form__select" id="rotation-angle">
                        <option value="90">90° Clockwise</option>
                        <option value="180">180°</option>
                        <option value="270">90° Counter-clockwise</option>
                    </select>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="rotate-execute" disabled>
                        <i class="ri-refresh-line"></i>
                        Rotate PDF
                    </button>
                </div>
            </div>
        `;
  },
    
  // Get convert tool HTML
  getConvertToolHTML() {
    return `
            <div class="tool__content">
                <p class="tool__description">Convert PDF files to other formats.</p>
                
                <!-- Upload Section with Database File Selection -->
                <section class="upload-section" id="convert-upload-section">
                    <div class="upload-section__header">
                        <i class="ri-upload-cloud-2-line upload-section__icon"></i>
                        <h3 class="upload-section__title">Select File</h3>
                        <div class="upload-section__mode-toggle">
                            <button type="button" class="mode-toggle-btn mode-toggle-btn--active" id="convert-upload-mode-btn" data-mode="upload">
                                <i class="ri-upload-cloud-line"></i> Upload Now
                            </button>
                            <button type="button" class="mode-toggle-btn" id="convert-select-mode-btn" data-mode="select">
                                <i class="ri-database-line"></i> Upload from Database
                            </button>
                        </div>
                    </div>

                    <div class="upload-mode-container" id="convert-upload-mode" style="display: block;">
                        <div class="upload-dropzone" id="convert-dropzone">
                            <i class="ri-upload-2-line upload-dropzone__icon"></i>
                            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
                            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: PDF</p>
                        </div>
                        <input type="file" id="convert-file-input" class="upload-file-input" accept=".pdf" data-feature="convert">
                        <div class="upload-buttons">
                            <button type="button" class="upload-btn" id="convert-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
                            <button type="button" class="upload-btn upload-btn--secondary" id="convert-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
                        </div>
                    </div>

                    <div class="select-mode-container" id="convert-select-mode" style="display: none;">
                        <div class="database-files-controls">
                            <div class="search-container">
                                <i class="ri-search-line search-icon"></i>
                                <input type="text" id="convert-file-search" class="file-search-input" placeholder="Search files by name...">
                            </div>
                            <select id="convert-source-filter" class="source-filter">
                                <option value="uploaded">Uploaded Files</option>
                                <option value="processed">Processed Files</option>
                                <option value="both">All Files</option>
                            </select>
                            <button type="button" class="refresh-btn" id="convert-refresh-files-btn" title="Refresh file list"><i class="ri-refresh-line"></i> Refresh</button>
                        </div>
                        <div class="database-files-container">
                            <div class="database-files-loading" id="convert-database-files-loading" style="display: none;">Loading files...</div>
                            <div class="database-files-empty" id="convert-database-files-empty" style="display: none;">No files found.</div>
                            <div class="database-files-list" id="convert-database-files-list"></div>
                        </div>
                        <div class="selection-actions">
                            <div class="selection-info"><span id="convert-selected-count">0</span> file(s) selected</div>
                            <div class="selection-buttons">
                                <button type="button" class="select-action-btn select-action-btn--secondary" id="convert-clear-selection-btn"><i class="ri-close-line"></i> Clear Selection</button>
                                <button type="button" class="select-action-btn select-action-btn--primary" id="convert-use-selected-btn" disabled><i class="ri-check-line"></i> Use Selected</button>
                            </div>
                        </div>
                    </div>
                </section>
                
                <div class="form__group">
                    <label class="form__label">Output Format</label>
                    <select class="form__select" id="output-format">
                        <option value="pdf_a">PDF/A (Archival Format)</option>
                        <option value="txt">Plain Text (.txt)</option>
                        <option value="html">HTML (.html)</option>
                        <option value="docx">Word Document (.docx)</option>
                        <option value="images">Images (.png)</option>
                    </select>
                    <small style="color: #888; margin-top: 4px; display: block;">PDF/A for archival, Text/HTML for content extraction, DOCX requires Pandoc, Images extracts all embedded images</small>
                </div>
                
                <div class="tool__actions">
                    <button class="btn btn--primary" id="convert-execute" disabled>
                        <i class="ri-file-transfer-line"></i>
                        Convert PDF
                    </button>
                </div>
            </div>
        `;
  },
    
  // Logout functionality
  async logout() {
    try {
      // Changed from POST to GET to match the backend route
      const response = await fetch('/logout', { method: 'GET' });
      if (response.ok) {
        this.state.isAuthenticated = false;
        this.state.currentUser = null;
        this.updateAuthUI();
        this.showToast('Logged out successfully', 'success');
        setTimeout(() => {
          window.location.href = '/';
        }, 1000);
      }
    } catch (error) {
      console.error('Logout error:', error);
      this.showToast('Error logging out', 'error');
    }
  },
    
  // Show toast notification
  showToast(message, type = 'success') {
    const toastContainer = document.querySelector('.toast-container') || this.createToastContainer();
        
    const toast = document.createElement('div');
    toast.className = `toast toast--${type}`;
        
    const iconMap = {
      success: 'ri-check-line',
      error: 'ri-error-warning-line',
      warning: 'ri-alert-line'
    };
        
    toast.innerHTML = `
            <i class="toast__icon ${iconMap[type] || iconMap.success}"></i>
            <div class="toast__message">${message}</div>
            <button class="toast__close">
                <i class="ri-close-line"></i>
            </button>
        `;
        
    toastContainer.appendChild(toast);
        
    // Show toast
    setTimeout(() => toast.classList.add('show'), 10);
        
    // Auto remove after 5 seconds
    const autoRemove = setTimeout(() => this.removeToast(toast), 5000);
        
    // Manual close
    const closeBtn = toast.querySelector('.toast__close');
    closeBtn.addEventListener('click', () => {
      clearTimeout(autoRemove);
      this.removeToast(toast);
    });
  },
    
  // Create toast container if it doesn't exist
  createToastContainer() {
    const container = document.createElement('div');
    container.className = 'toast-container';
    document.body.appendChild(container);
    return container;
  },
    
  // Remove toast
  removeToast(toast) {
    toast.classList.remove('show');
    setTimeout(() => {
      if (toast.parentNode) {
        toast.parentNode.removeChild(toast);
      }
    }, 300);
  },
    
  // Format file size
  formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  },
    
  // Validate file
  validateFile(file, options = {}) {
    const { maxSize = 50 * 1024 * 1024, allowedTypes = ['application/pdf'] } = options;
        
    // Check file type
    if (!allowedTypes.includes(file.type)) {
      return { valid: false, error: 'Please select a PDF file' };
    }
        
    // Check file size
    if (file.size > maxSize) {
      return { valid: false, error: `File size exceeds ${this.formatFileSize(maxSize)} limit` };
    }
        
    return { valid: true };
  },

  // ==================== Conversion Tools HTML Generators ====================
  
  getWordToPdfToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert Word documents (.docx) to PDF format.</p>
        
        <section class="upload-section" id="word-to-pdf-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select Word Document</h3>
          </div>
          
          <div class="upload-dropzone" id="word-to-pdf-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .docx, .doc</p>
          </div>
          <input type="file" id="word-to-pdf-file-input" class="upload-file-input" accept=".docx,.doc" data-feature="word-to-pdf">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="word-to-pdf-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="word-to-pdf-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="word-to-pdf-execute" disabled>
            <i class="ri-file-pdf-line"></i>
            Convert to PDF
          </button>
        </div>
      </div>
    `;
  },
  
  getPowerpointToPdfToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert PowerPoint presentations (.pptx) to PDF format.</p>
        
        <section class="upload-section" id="powerpoint-to-pdf-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select PowerPoint Presentation</h3>
          </div>
          
          <div class="upload-dropzone" id="powerpoint-to-pdf-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .pptx, .ppt</p>
          </div>
          <input type="file" id="powerpoint-to-pdf-file-input" class="upload-file-input" accept=".pptx,.ppt" data-feature="powerpoint-to-pdf">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="powerpoint-to-pdf-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="powerpoint-to-pdf-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="powerpoint-to-pdf-execute" disabled>
            <i class="ri-file-pdf-line"></i>
            Convert to PDF
          </button>
        </div>
      </div>
    `;
  },
  
  getExcelToPdfToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert Excel spreadsheets (.xlsx) to PDF format.</p>
        
        <section class="upload-section" id="excel-to-pdf-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select Excel File</h3>
          </div>
          
          <div class="upload-dropzone" id="excel-to-pdf-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .xlsx, .xls</p>
          </div>
          <input type="file" id="excel-to-pdf-file-input" class="upload-file-input" accept=".xlsx,.xls" data-feature="excel-to-pdf">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="excel-to-pdf-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="excel-to-pdf-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="excel-to-pdf-execute" disabled>
            <i class="ri-file-pdf-line"></i>
            Convert to PDF
          </button>
        </div>
      </div>
    `;
  },
  
  getHtmlToPdfToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert HTML documents or web content to PDF format.</p>
        
        <section class="upload-section" id="html-to-pdf-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select HTML File or Enter URL</h3>
          </div>
          
          <div class="upload-dropzone" id="html-to-pdf-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .html, .htm</p>
          </div>
          <input type="file" id="html-to-pdf-file-input" class="upload-file-input" accept=".html,.htm" data-feature="html-to-pdf">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="html-to-pdf-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="html-to-pdf-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="form__group">
          <label class="form__label">Or Enter URL</label>
          <input type="url" class="form__input" id="html-to-pdf-url" placeholder="https://example.com">
        </div>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="html-to-pdf-execute" disabled>
            <i class="ri-file-pdf-line"></i>
            Convert to PDF
          </button>
        </div>
      </div>
    `;
  },
  
  getPdfToPowerpointToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert PDF documents to PowerPoint presentation format.</p>
        
        <section class="upload-section" id="pdf-to-powerpoint-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select PDF File</h3>
          </div>
          
          <div class="upload-dropzone" id="pdf-to-powerpoint-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .pdf</p>
          </div>
          <input type="file" id="pdf-to-powerpoint-file-input" class="upload-file-input" accept=".pdf" data-feature="pdf-to-powerpoint">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="pdf-to-powerpoint-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="pdf-to-powerpoint-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="pdf-to-powerpoint-execute" disabled>
            <i class="ri-file-ppt-line"></i>
            Convert to PowerPoint
          </button>
        </div>
      </div>
    `;
  },

  // Unlock PDF Tool Template
  getUnlockToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Remove password protection from PDF files.</p>
        
        <section class="upload-section" id="unlock-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select Protected PDF</h3>
          </div>
          
          <div class="upload-dropzone" id="unlock-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .pdf</p>
          </div>
          <input type="file" id="unlock-file-input" class="upload-file-input" accept=".pdf" data-feature="unlock">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="unlock-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="unlock-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="form__group">
          <label class="form__label">PDF Password</label>
          <input type="password" class="form__input" id="unlock-password" placeholder="Enter the PDF password">
          <p class="form__help">Enter the password used to protect this PDF</p>
        </div>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="unlock-execute" disabled>
            <i class="ri-lock-unlock-line"></i>
            Unlock PDF
          </button>
        </div>
      </div>
    `;
  },

  // Repair PDF Tool Template
  getRepairToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Repair corrupted or damaged PDF files.</p>
        
        <section class="upload-section" id="repair-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select Damaged PDF</h3>
          </div>
          
          <div class="upload-dropzone" id="repair-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .pdf</p>
          </div>
          <input type="file" id="repair-file-input" class="upload-file-input" accept=".pdf" data-feature="repair">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="repair-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="repair-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="repair-execute" disabled>
            <i class="ri-tools-line"></i>
            Repair PDF
          </button>
        </div>
      </div>
    `;
  },

  // PDF to JPG Tool Template
  getPdfToJpgToolHTML() {
    return `
      <div class="tool__content">
        <p class="tool__description">Convert PDF pages to JPG images.</p>
        
        <section class="upload-section" id="pdf-to-jpg-upload-section">
          <div class="upload-section__header">
            <i class="ri-upload-cloud-2-line upload-section__icon"></i>
            <h3 class="upload-section__title">Select PDF File</h3>
          </div>
          
          <div class="upload-dropzone" id="pdf-to-jpg-dropzone">
            <i class="ri-upload-2-line upload-dropzone__icon"></i>
            <p class="upload-dropzone__text">Drag and drop files here or <span class="upload-dropzone__highlight">click to browse</span></p>
            <p style="color: #999; font-size: 0.85rem; margin: 0;">Supported formats: .pdf</p>
          </div>
          <input type="file" id="pdf-to-jpg-file-input" class="upload-file-input" accept=".pdf" data-feature="pdf-to-jpg">
          <div class="upload-buttons">
            <button type="button" class="upload-btn" id="pdf-to-jpg-browse-btn"><i class="ri-folder-open-line"></i> Browse Files</button>
            <button type="button" class="upload-btn upload-btn--secondary" id="pdf-to-jpg-clear-btn"><i class="ri-refresh-line"></i> Clear</button>
          </div>
        </section>
        
        <div class="form__group">
          <label class="form__label">Image Quality (DPI)</label>
          <select class="form__select" id="pdf-to-jpg-dpi">
            <option value="72">72 DPI (Screen quality)</option>
            <option value="150" selected>150 DPI (Standard quality)</option>
            <option value="300">300 DPI (High quality)</option>
            <option value="600">600 DPI (Print quality)</option>
          </select>
        </div>
        
        <div class="form__group">
          <label class="form__label">Pages to Convert</label>
          <input type="text" class="form__input" id="pdf-to-jpg-pages" placeholder="e.g., 1,3,5-7 or leave empty for all pages">
          <p class="form__help">Leave empty to convert all pages</p>
        </div>
        
        <div class="tool__actions">
          <button class="btn btn--primary" id="pdf-to-jpg-execute" disabled>
            <i class="ri-image-line"></i>
            Convert to Images
          </button>
        </div>
      </div>
    `;
  }

};

// Global function for opening tools (called from HTML)
function openTool(toolName) {
  App.openTool(toolName);
}

// Initialize app when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
  App.init();
});

// Make App and openTool available globally
window.App = App;
window.openTool = openTool;