/**
 * Upload Section Handler
 * Provides reusable functionality for file uploads across features
 * 
 * Usage:
 * const uploadHandler = new UploadSectionHandler({
 *     featureName: 'compress',
 *     uploadEndpoint: '/enhanced/compress-upload',
 *     filesEndpoint: '/api/files/compress',
 *     allowedExtensions: ['pdf'],
 *     maxFileSize: 1024 * 1024 * 100  // 100MB
 * });
 * uploadHandler.init();
 */

class UploadSectionHandler {
    constructor(config = {}) {
        this.featureName = config.featureName || 'feature';
        this.uploadEndpoint = config.uploadEndpoint || '/enhanced/' + this.featureName + '-upload';
        this.filesEndpoint = config.filesEndpoint || '/api/files';
        this.allowedExtensions = config.allowedExtensions || ['pdf'];
        this.maxFileSize = config.maxFileSize || (1024 * 1024 * 100); // 100MB default
        this.onUploadSuccess = config.onUploadSuccess || (() => {});
        this.onUploadError = config.onUploadError || (() => {});
        this.onFilesLoaded = config.onFilesLoaded || (() => {});
        
        // DOM elements
        this.elements = {};
    }

    /**
     * Initialize the upload handler
     */
    init() {
        this.cacheElements();
        this.setupEventListeners();
        this.setupModeToggle();
        this.setupDatabaseFileSelection();
        this.loadUploadedFiles();
    }

    /**
     * Cache DOM elements for quick access
     */
    cacheElements() {
        const prefix = `${this.featureName}-`;
        this.elements = {
            section: document.getElementById(`${prefix}upload-section`),
            dropzone: document.getElementById(`${prefix}dropzone`),
            fileInput: document.getElementById(`${prefix}file-input`),
            browseBtn: document.getElementById(`${prefix}browse-btn`),
            clearBtn: document.getElementById(`${prefix}clear-btn`),
            progress: document.getElementById(`${prefix}upload-progress`),
            progressBar: document.getElementById(`${prefix}upload-bar`),
            progressPercentage: document.getElementById(`${prefix}upload-percentage`),
            fileName: document.getElementById(`${prefix}file-name`),
            filesContainer: document.getElementById(`${prefix}files-container`)
        };

        // Verify all elements exist
        const missingElements = Object.keys(this.elements).filter(
            key => !this.elements[key] && key !== 'section'
        );
        
        if (missingElements.length > 0) {
            console.warn(`Upload handler: Missing elements: ${missingElements.join(', ')}`);
        }
    }

    /**
     * Setup event listeners
     */
    setupEventListeners() {
        if (!this.elements.dropzone) return;

        // Browse button
        if (this.elements.browseBtn) {
            this.elements.browseBtn.addEventListener('click', () => {
                this.elements.fileInput.click();
            });
        }

        // File input change
        if (this.elements.fileInput) {
            this.elements.fileInput.addEventListener('change', (e) => {
                this.handleFilesSelected(e.target.files);
            });
        }

        // Clear button
        if (this.elements.clearBtn) {
            this.elements.clearBtn.addEventListener('click', () => {
                this.clearUploadForm();
            });
        }

        // Dropzone events
        this.elements.dropzone.addEventListener('dragover', (e) => this.handleDragOver(e));
        this.elements.dropzone.addEventListener('dragleave', (e) => this.handleDragLeave(e));
        this.elements.dropzone.addEventListener('drop', (e) => this.handleDropped(e));
        this.elements.dropzone.addEventListener('click', () => {
            this.elements.fileInput.click();
        });
    }

    /**
     * Handle drag over
     */
    handleDragOver(e) {
        e.preventDefault();
        e.stopPropagation();
        this.elements.dropzone.classList.add('active');
    }

    /**
     * Handle drag leave
     */
    handleDragLeave(e) {
        e.preventDefault();
        e.stopPropagation();
        this.elements.dropzone.classList.remove('active');
    }

    /**
     * Handle dropped files
     */
    handleDropped(e) {
        e.preventDefault();
        e.stopPropagation();
        this.elements.dropzone.classList.remove('active');
        
        const files = e.dataTransfer.files;
        this.handleFilesSelected(files);
    }

    /**
     * Handle selected files
     */
    async handleFilesSelected(files) {
        if (files.length === 0) return;

        // Validate files
        const validFiles = Array.from(files).filter(file => this.validateFile(file));
        
        if (validFiles.length === 0) {
            this.showToast('No valid files selected', 'error');
            return;
        }

        // Upload files
        for (const file of validFiles) {
            await this.uploadFile(file);
        }

        // Refresh file list
        await this.loadUploadedFiles();
    }

    /**
     * Validate file
     */
    validateFile(file) {
        // Check extension
        const extension = file.name.split('.').pop().toLowerCase();
        if (!this.allowedExtensions.includes(extension)) {
            this.showToast(
                `Invalid file type: ${file.name}. Allowed: ${this.allowedExtensions.join(', ')}`,
                'error'
            );
            return false;
        }

        // Check size
        if (file.size > this.maxFileSize) {
            const maxSizeMB = (this.maxFileSize / (1024 * 1024)).toFixed(1);
            this.showToast(
                `File too large: ${file.name}. Max size: ${maxSizeMB}MB`,
                'error'
            );
            return false;
        }

        return true;
    }

    /**
     * Upload a single file
     */
    async uploadFile(file) {
        // Show progress
        this.elements.progress.classList.add('active');
        if (this.elements.fileName) {
            this.elements.fileName.textContent = file.name;
        }

        const formData = new FormData();
        formData.append('file', file);

        try {
            // Add CSRF token
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content;
            if (csrfToken) {
                formData.append('csrf_token', csrfToken);
            }

            const response = await fetch(this.uploadEndpoint, {
                method: 'POST',
                body: formData,
                headers: {
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });

            const data = await response.json();

            if (response.ok) {
                this.showToast(`${file.name} uploaded successfully!`, 'success');
                this.onUploadSuccess(data);
            } else {
                const errorMsg = data.error || data.message || 'Upload failed';
                this.showToast(`Upload failed: ${errorMsg}`, 'error');
                this.onUploadError(data);
            }
        } catch (error) {
            console.error('Upload error:', error);
            this.showToast(`Upload error: ${error.message}`, 'error');
            this.onUploadError(error);
        } finally {
            this.elements.progress.classList.remove('active');
            this.clearUploadForm();
        }
    }

    /**
     * Load uploaded files from the database
     */
    async loadUploadedFiles() {
        try {
            const response = await fetch(this.filesEndpoint, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });

            if (!response.ok) {
                throw new Error(`Failed to load files: ${response.statusText}`);
            }

            const data = await response.json();
            const files = data.files || data || [];

            if (!Array.isArray(files)) {
                console.warn('Invalid files response format');
                return;
            }

            this.displayUploadedFiles(files);
            this.onFilesLoaded(files);
        } catch (error) {
            console.error('Error loading files:', error);
            // Show empty state instead of error
            this.displayUploadedFiles([]);
        }
    }

    /**
     * Display uploaded files
     */
    displayUploadedFiles(files) {
        if (!this.elements.filesContainer) return;

        if (files.length === 0) {
            this.elements.filesContainer.innerHTML = `
                <div class="uploaded-files__empty">
                    <i class="ri-inbox-line" style="font-size: 2rem; color: #ccc;"></i>
                    <p>No files uploaded yet. Upload your first file above.</p>
                </div>
            `;
            return;
        }

        // Sort files by date (most recent first)
        files.sort((a, b) => {
            const dateA = new Date(a.upload_date || a.created_at || a.processing_date || 0);
            const dateB = new Date(b.upload_date || b.created_at || b.processing_date || 0);
            return dateB - dateA;
        });

        // Limit to most recent 5 files
        const recentFiles = files.slice(0, 5);

        const filesList = recentFiles.map(file => this.createFileItemHTML(file)).join('');
        
        this.elements.filesContainer.innerHTML = `
            <ul class="uploaded-files__list">
                ${filesList}
            </ul>
        `;

        // Attach event listeners to action buttons
        this.attachFileItemListeners();
    }

    /**
     * Create HTML for a file item
     */
    createFileItemHTML(file) {
        const fileSize = this.formatFileSize(file.file_size);
        const uploadDate = this.formatDate(file.upload_date || file.created_at || file.processing_date);
        const fileName = file.original_filename || file.filename;
        const processingType = file.processing_type ? `(${file.processing_type})` : '';

        return `
            <li class="file-item" data-file-id="${file.id}">
                <div class="file-item__header">
                    <i class="ri-file-pdf-line file-item__icon"></i>
                    <h4 class="file-item__name" title="${fileName}">${fileName}</h4>
                </div>
                
                <div class="file-item__meta">
                    <div class="file-item__meta-row">
                        <span class="file-item__meta-label">Size:</span>
                        <span>${fileSize}</span>
                    </div>
                    <div class="file-item__meta-row">
                        <span class="file-item__meta-label">Date:</span>
                        <span>${uploadDate}</span>
                    </div>
                    ${processingType ? `
                    <div class="file-item__meta-row">
                        <span class="file-item__meta-label">Type:</span>
                        <span>${processingType}</span>
                    </div>
                    ` : ''}
                </div>

                <div class="file-item__actions">
                    <a href="/download?id=${file.id}" class="file-item__action file-item__action--download" 
                       title="Download file">
                        <i class="ri-download-line"></i> Download
                    </a>
                    <button class="file-item__action file-item__action--copy" 
                            data-file-id="${file.id}" 
                            title="Copy file ID to clipboard">
                        <i class="ri-file-copy-line"></i> Copy ID
                    </button>
                    <button class="file-item__action file-item__action--delete" 
                            data-file-id="${file.id}" 
                            title="Delete file">
                        <i class="ri-delete-bin-line"></i> Delete
                    </button>
                </div>
            </li>
        `;
    }

    /**
     * Attach event listeners to file item action buttons
     */
    attachFileItemListeners() {
        // Copy ID buttons
        this.elements.filesContainer.querySelectorAll('.file-item__action--copy').forEach(btn => {
            btn.addEventListener('click', (e) => {
                const fileId = e.currentTarget.dataset.fileId;
                navigator.clipboard.writeText(fileId).then(() => {
                    this.showToast('File ID copied to clipboard!', 'success');
                });
            });
        });

        // Delete buttons
        this.elements.filesContainer.querySelectorAll('.file-item__action--delete').forEach(btn => {
            btn.addEventListener('click', async (e) => {
                const fileId = e.currentTarget.dataset.fileId;
                if (confirm('Are you sure you want to delete this file?')) {
                    await this.deleteFile(fileId);
                }
            });
        });
    }

    /**
     * Delete a file
     */
    async deleteFile(fileId) {
        try {
            const response = await fetch(`/delete/${fileId}`, {
                method: 'DELETE',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });

            if (response.ok) {
                this.showToast('File deleted successfully', 'success');
                await this.loadUploadedFiles();
            } else {
                const data = await response.json();
                this.showToast(`Delete failed: ${data.error || 'Unknown error'}`, 'error');
            }
        } catch (error) {
            console.error('Delete error:', error);
            this.showToast(`Delete error: ${error.message}`, 'error');
        }
    }

    /**
     * Clear upload form
     */
    clearUploadForm() {
        if (this.elements.fileInput) {
            this.elements.fileInput.value = '';
        }
        if (this.elements.dropzone) {
            this.elements.dropzone.classList.remove('active');
        }
        if (this.elements.progress) {
            this.elements.progress.classList.remove('active');
        }
    }

    /**
     * Show toast notification
     */
    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `upload-toast upload-toast--${type}`;
        toast.textContent = message;
        
        document.body.appendChild(toast);
        
        setTimeout(() => {
            toast.style.animation = 'slideOut 0.3s ease-out forwards';
            setTimeout(() => toast.remove(), 300);
        }, 3000);
    }

    /**
     * Format file size
     */
    formatFileSize(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
    }

    /**
     * Format date
     */
    formatDate(dateString) {
        try {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric',
                hour: '2-digit',
                minute: '2-digit'
            });
        } catch {
            return 'Unknown date';
        }
    }

    // ==================== DATABASE FILE SELECTION ====================
    
    /**
     * Setup mode toggle functionality (Upload vs Select mode)
     */
    setupModeToggle() {
        const prefix = `${this.featureName}-`;
        
        const uploadModeBtn = document.getElementById(`${prefix}upload-mode-btn`);
        const selectModeBtn = document.getElementById(`${prefix}select-mode-btn`);
        const uploadModeContainer = document.getElementById(`${prefix}upload-mode`);
        const selectModeContainer = document.getElementById(`${prefix}select-mode`);
        
        if (!uploadModeBtn || !selectModeBtn) return;
        
        uploadModeBtn.addEventListener('click', () => {
            this.switchMode('upload', uploadModeBtn, selectModeBtn, uploadModeContainer, selectModeContainer);
        });
        
        selectModeBtn.addEventListener('click', () => {
            this.switchMode('select', uploadModeBtn, selectModeBtn, uploadModeContainer, selectModeContainer);
            this.loadDatabaseFiles(); // Load files when switching to select mode
        });
    }
    
    /**
     * Switch between upload and select modes
     */
    switchMode(mode, uploadBtn, selectBtn, uploadContainer, selectContainer) {
        if (mode === 'upload') {
            uploadContainer.style.display = 'block';
            selectContainer.style.display = 'none';
            uploadBtn.classList.add('mode-toggle-btn--active');
            selectBtn.classList.remove('mode-toggle-btn--active');
        } else {
            uploadContainer.style.display = 'none';
            selectContainer.style.display = 'block';
            uploadBtn.classList.remove('mode-toggle-btn--active');
            selectBtn.classList.add('mode-toggle-btn--active');
        }
    }
    
    /**
     * Setup database file selection UI
     */
    setupDatabaseFileSelection() {
        const prefix = `${this.featureName}-`;
        
        // Search input
        const searchInput = document.getElementById(`${prefix}file-search`);
        if (searchInput) {
            searchInput.addEventListener('input', (e) => {
                clearTimeout(this.searchTimeout);
                this.searchTimeout = setTimeout(() => {
                    this.loadDatabaseFiles(e.target.value);
                }, 300);
            });
        }
        
        // Source filter
        const sourceFilter = document.getElementById(`${prefix}source-filter`);
        if (sourceFilter) {
            sourceFilter.addEventListener('change', (e) => {
                this.loadDatabaseFiles(null, e.target.value);
            });
        }
        
        // Refresh button
        const refreshBtn = document.getElementById(`${prefix}refresh-files-btn`);
        if (refreshBtn) {
            refreshBtn.addEventListener('click', () => {
                this.loadDatabaseFiles();
            });
        }
        
        // Clear selection button
        const clearSelectionBtn = document.getElementById(`${prefix}clear-selection-btn`);
        if (clearSelectionBtn) {
            clearSelectionBtn.addEventListener('click', () => {
                this.clearDatabaseFileSelection();
            });
        }
        
        // Use selected button
        const useSelectedBtn = document.getElementById(`${prefix}use-selected-btn`);
        if (useSelectedBtn) {
            useSelectedBtn.addEventListener('click', () => {
                this.useDatabaseFilesSelection();
            });
        }
    }
    
    /**
     * Load database files from the API
     */
    async loadDatabaseFiles(search = null, source = null) {
        const prefix = `${this.featureName}-`;
        const loadingEl = document.getElementById(`${prefix}database-files-loading`);
        const listEl = document.getElementById(`${prefix}database-files-list`);
        const emptyEl = document.getElementById(`${prefix}database-files-empty`);
        
        if (!listEl) return;
        
        // Show loading state
        if (loadingEl) loadingEl.style.display = 'flex';
        if (listEl) listEl.innerHTML = '';
        if (emptyEl) emptyEl.style.display = 'none';
        
        try {
            // Get search and source from UI if not provided
            if (search === null) {
                const searchInput = document.getElementById(`${prefix}file-search`);
                search = searchInput ? searchInput.value : '';
            }
            
            if (source === null) {
                const sourceFilter = document.getElementById(`${prefix}source-filter`);
                source = sourceFilter ? sourceFilter.value : 'uploaded';
            }
            
            // Build query string
            const params = new URLSearchParams({
                limit: 50,
                offset: 0,
                source: source
            });
            
            if (search && search.trim()) {
                params.append('search', search);
            }
            
            const response = await fetch(`/api/database-files?${params.toString()}`, {
                method: 'GET',
                headers: {
                    'Content-Type': 'application/json',
                    'X-Requested-With': 'XMLHttpRequest'
                }
            });
            
            if (!response.ok) {
                throw new Error(`Failed to load database files: ${response.statusText}`);
            }
            
            const data = await response.json();
            const files = data.files || [];
            
            if (loadingEl) loadingEl.style.display = 'none';
            
            if (files.length === 0) {
                if (emptyEl) emptyEl.style.display = 'flex';
                if (listEl) listEl.innerHTML = '';
            } else {
                if (emptyEl) emptyEl.style.display = 'none';
                this.displayDatabaseFiles(files);
            }
        } catch (error) {
            console.error('Error loading database files:', error);
            if (loadingEl) loadingEl.style.display = 'none';
            if (emptyEl) emptyEl.style.display = 'flex';
            this.showToast(`Failed to load files: ${error.message}`, 'error');
        }
    }
    
    /**
     * Display database files for selection
     */
    displayDatabaseFiles(files) {
        const prefix = `${this.featureName}-`;
        const listEl = document.getElementById(`${prefix}database-files-list`);
        
        if (!listEl) return;
        
        const fileItems = files.map(file => this.createDatabaseFileItem(file)).join('');
        listEl.innerHTML = fileItems;
        
        // Attach event listeners
        this.attachDatabaseFileItemListeners();
    }
    
    /**
     * Create HTML for a database file item
     */
    createDatabaseFileItem(file) {
        const fileSize = this.formatFileSize(file.file_size);
        const uploadDate = this.formatDate(file.created_at);
        const fileName = file.original_filename || file.filename;
        const source = file.source === 'processed' ? 'Processed' : 'Uploaded';
        const sourceClass = file.source === 'processed' ? 'processed' : 'uploaded';
        const itemId = `${this.featureName}-db-file-${file.id}`;
        
        return `
            <div class="database-file-item" id="${itemId}" data-file-id="${file.id}" data-file-source="${file.source}" data-source-table="${file.source_table}">
                <input 
                    type="checkbox" 
                    class="database-file-checkbox" 
                    data-file-id="${file.id}"
                    aria-label="Select ${fileName}"
                >
                <i class="ri-file-pdf-line database-file-icon"></i>
                <div class="database-file-info">
                    <div class="database-file-name">${this.escapeHtml(fileName)}</div>
                    <div class="database-file-meta">
                        <span class="database-file-size">${fileSize}</span>
                        <span class="database-file-date">${uploadDate}</span>
                        <span class="database-file-source database-file-source--${sourceClass}">${source}</span>
                    </div>
                </div>
            </div>
        `;
    }
    
    /**
     * Attach event listeners to database file items
     */
    attachDatabaseFileItemListeners() {
        const prefix = `${this.featureName}-`;
        
        this.elements.filesContainer = document.getElementById(`${prefix}files-container`);
        
        const checkboxes = document.querySelectorAll(`#${prefix}database-files-list .database-file-checkbox`);
        
        checkboxes.forEach(checkbox => {
            checkbox.addEventListener('change', (e) => {
                this.updateSelectionCount();
                this.updateUseSelectedButton();
                
                // Update visual state
                const item = e.target.closest('.database-file-item');
                if (item) {
                    if (e.target.checked) {
                        item.classList.add('database-file-item--selected');
                    } else {
                        item.classList.remove('database-file-item--selected');
                    }
                }
            });
        });
        
        // Click on file item to toggle checkbox
        const fileItems = document.querySelectorAll(`#${prefix}database-files-list .database-file-item`);
        fileItems.forEach(item => {
            item.addEventListener('click', (e) => {
                if (e.target.closest('.database-file-checkbox')) return; // Don't double-toggle
                
                const checkbox = item.querySelector('.database-file-checkbox');
                if (checkbox) {
                    checkbox.checked = !checkbox.checked;
                    checkbox.dispatchEvent(new Event('change', { bubbles: true }));
                }
            });
        });
    }
    
    /**
     * Update selection count display
     */
    updateSelectionCount() {
        const prefix = `${this.featureName}-`;
        const selectedCount = document.querySelectorAll(
            `#${prefix}database-files-list .database-file-checkbox:checked`
        ).length;
        
        const countEl = document.getElementById(`${prefix}selected-count`);
        if (countEl) {
            countEl.textContent = selectedCount;
        }
    }
    
    /**
     * Update use selected button state
     */
    updateUseSelectedButton() {
        const prefix = `${this.featureName}-`;
        const selectedCount = document.querySelectorAll(
            `#${prefix}database-files-list .database-file-checkbox:checked`
        ).length;
        
        const useBtn = document.getElementById(`${prefix}use-selected-btn`);
        if (useBtn) {
            useBtn.disabled = selectedCount === 0;
        }
    }
    
    /**
     * Clear database file selection
     */
    clearDatabaseFileSelection() {
        const prefix = `${this.featureName}-`;
        const checkboxes = document.querySelectorAll(
            `#${prefix}database-files-list .database-file-checkbox`
        );
        
        checkboxes.forEach(checkbox => {
            checkbox.checked = false;
            const item = checkbox.closest('.database-file-item');
            if (item) {
                item.classList.remove('database-file-item--selected');
            }
        });
        
        this.updateSelectionCount();
        this.updateUseSelectedButton();
    }
    
    /**
     * Get selected database files
     */
    getSelectedDatabaseFiles() {
        const prefix = `${this.featureName}-`;
        const selectedCheckboxes = document.querySelectorAll(
            `#${prefix}database-files-list .database-file-checkbox:checked`
        );
        
        const selectedFiles = [];
        selectedCheckboxes.forEach(checkbox => {
            const item = checkbox.closest('.database-file-item');
            if (item) {
                selectedFiles.push({
                    id: checkbox.dataset.fileId,
                    source: item.dataset.fileSource,
                    sourceTable: item.dataset.sourceTable
                });
            }
        });
        
        return selectedFiles;
    }
    
    /**
     * Use selected database files
     */
    useDatabaseFilesSelection() {
        const selectedFiles = this.getSelectedDatabaseFiles();
        
        if (selectedFiles.length === 0) {
            this.showToast('Please select at least one file', 'error');
            return;
        }
        
        // Call the on success callback with selected files
        this.onUploadSuccess({
            success: true,
            source: 'database',
            selectedFiles: selectedFiles,
            message: `${selectedFiles.length} file(s) selected from database`
        });
    }
    
    /**
     * Escape HTML to prevent XSS
     */
    escapeHtml(text) {
        const map = {
            '&': '&amp;',
            '<': '&lt;',
            '>': '&gt;',
            '"': '&quot;',
            "'": '&#039;'
        };
        return text.replace(/[&<>"']/g, m => map[m]);
    }
}

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = UploadSectionHandler;
}

