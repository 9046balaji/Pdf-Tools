/**
 * Dashboard functionality for PDF Tool
 * Handles file management, uploads, and operations
 */

const Dashboard = {
  files: [],
  selectedFiles: new Set(),
  
  // File operation names mapping
  operationNames: {
    extract: 'extracted',
    extract_text: 'extracted_text',
    rotate: 'rotated',
    split: 'split',
    merge: 'merged',
    compress: 'compressed',
    convert: 'converted',
    delete: 'deleted'
  },
    
  // Generate output filename based on operation and original filename
  generateOutputFilename(operationName, originalFilename) {
    // Remove file extension
    const nameWithoutExt = originalFilename.replace(/\.[^/.]+$/, '');
    const extension = originalFilename.match(/\.[^/.]+$/)?.[0] || '.pdf';
    
    // Get the operation name from mapping or use as-is
    const opName = this.operationNames[operationName] || operationName;
    
    // Generate filename: operationname_originalfilename
    return `${opName}_${nameWithoutExt}${extension}`;
  },
  
  // Format file size to human-readable format
  formatFileSize(bytes) {
    if (bytes === 0) return '0 B';
    if (bytes === null || bytes === undefined) return 'Unknown';
    
    const k = 1024;
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
  },
  
  // Sort files based on criteria
  sortFiles(section, sortBy) {
    const { uploaded, processed } = this.categorizeFiles();
    const filesToSort = section === 'uploaded' ? uploaded : processed;
    
    let sortedFiles = [...filesToSort];
    
    switch (sortBy) {
      case 'date-desc':
        sortedFiles.sort((a, b) => new Date(b.upload_date) - new Date(a.upload_date));
        break;
      case 'date-asc':
        sortedFiles.sort((a, b) => new Date(a.upload_date) - new Date(b.upload_date));
        break;
      case 'name-asc':
        sortedFiles.sort((a, b) => {
          const nameA = (a.original_filename || a.filename).toLowerCase();
          const nameB = (b.original_filename || b.filename).toLowerCase();
          return nameA.localeCompare(nameB);
        });
        break;
      case 'name-desc':
        sortedFiles.sort((a, b) => {
          const nameA = (a.original_filename || a.filename).toLowerCase();
          const nameB = (b.original_filename || b.filename).toLowerCase();
          return nameB.localeCompare(nameA);
        });
        break;
      case 'size-desc':
        sortedFiles.sort((a, b) => (b.file_size || 0) - (a.file_size || 0));
        break;
      case 'size-asc':
        sortedFiles.sort((a, b) => (a.file_size || 0) - (b.file_size || 0));
        break;
      default:
        sortedFiles.sort((a, b) => new Date(b.upload_date) - new Date(a.upload_date));
    }
    
    // Re-render the files with new sort order
    const uploadedContainer = document.getElementById('uploaded-files-container');
    const processedContainer = document.getElementById('processed-files-container');
    
    if (section === 'uploaded' && uploadedContainer) {
      this.renderCategoryFiles(uploadedContainer, sortedFiles, 'uploaded');
    } else if (section === 'processed' && processedContainer) {
      this.renderCategoryFiles(processedContainer, sortedFiles, 'processed');
    }
  },
    
  // Initialize dashboard
  init() {
    this.setupFileUpload();
    this.loadFiles();
    this.setupEventListeners();
    this.restoreSectionStates();
    this.loadDashboardStats();
    console.log('Dashboard initialized');
  },
  
  // Load dashboard statistics
  async loadDashboardStats() {
    try {
      const response = await fetch('/api/dashboard/stats', {
        method: 'GET',
        credentials: 'include',
        headers: {
          'Accept': 'application/json'
        }
      });
      
      if (!response.ok) {
        console.warn('Failed to load dashboard stats');
        return;
      }
      
      const data = await response.json();
      
      if (data.success && data.stats) {
        this.updateStatsDisplay(data.stats);
      }
    } catch (error) {
      console.warn('Error loading dashboard stats:', error);
    }
  },
  
  // Update stats display on dashboard
  updateStatsDisplay(stats) {
    const statUploaded = document.getElementById('stat-uploaded');
    const statProcessed = document.getElementById('stat-processed');
    const statStorage = document.getElementById('stat-storage');
    const statOperations = document.getElementById('stat-operations');
    
    if (statUploaded) {
      statUploaded.textContent = stats.uploaded_files || 0;
    }
    
    if (statProcessed) {
      statProcessed.textContent = stats.processed_files || 0;
    }
    
    if (statStorage) {
      statStorage.textContent = this.formatFileSize(stats.total_storage_bytes || 0);
    }
    
    if (statOperations) {
      // Count total operations from breakdown
      const totalOps = Object.values(stats.operations_breakdown || {}).reduce((a, b) => a + b, 0);
      statOperations.textContent = totalOps || stats.processed_files || 0;
    }
  },
  
  // Restore section states from localStorage
  restoreSectionStates() {
    const uploadedOpen = localStorage.getItem('uploaded-section-open') === 'true';
    const processedOpen = localStorage.getItem('processed-section-open') === 'true';
    
    const uploadedSidebar = document.getElementById('uploaded-sidebar');
    const processedSidebar = document.getElementById('processed-sidebar');
    
    if (uploadedSidebar && uploadedOpen) {
      uploadedSidebar.classList.add('sidebar--open');
      const uploadedHeader = uploadedSidebar.querySelector('.sidebar__header-bar');
      if (uploadedHeader) uploadedHeader.style.display = 'flex';
    }
    
    if (processedSidebar && processedOpen) {
      processedSidebar.classList.add('sidebar--open');
      const processedHeader = processedSidebar.querySelector('.sidebar__header-bar');
      if (processedHeader) processedHeader.style.display = 'flex';
    }
  },
  
  // Toggle section (uploaded or processed) visibility
  toggleSection(section) {
    const sectionId = section === 'uploaded' ? 'uploaded-sidebar' : 'processed-sidebar';
    const sidebar = document.getElementById(sectionId);
    if (!sidebar) return;
    
    sidebar.classList.toggle('sidebar--open');
    
    // Show/hide header bar
    const headerBar = sidebar.querySelector('.sidebar__header-bar');
    if (headerBar) {
      const isOpen = sidebar.classList.contains('sidebar--open');
      headerBar.style.display = isOpen ? 'flex' : 'none';
    }
    
    // Save state to localStorage
    const isOpen = sidebar.classList.contains('sidebar--open');
    localStorage.setItem(`${section}-section-open`, isOpen);
  },
  
  // Update file badges count
  updateBadges() {
    const { uploaded, processed } = this.categorizeFiles();
    
    const uploadedBadge = document.getElementById('uploaded-badge');
    const processedBadge = document.getElementById('processed-badge');
    
    if (uploadedBadge) uploadedBadge.textContent = uploaded.length;
    if (processedBadge) processedBadge.textContent = processed.length;
  },
    
  // Setup file upload functionality
  setupFileUpload() {
    const uploadArea = document.getElementById('dashboard-upload');
    const fileInput = document.getElementById('dashboard-files');
        
    if (!uploadArea || !fileInput) return;
        
    // Click to upload
    uploadArea.addEventListener('click', () => {
      fileInput.click();
    });
        
    // Drag and drop
    uploadArea.addEventListener('dragover', (e) => {
      e.preventDefault();
      uploadArea.classList.add('dragover');
    });
        
    uploadArea.addEventListener('dragleave', () => {
      uploadArea.classList.remove('dragover');
    });
        
    uploadArea.addEventListener('drop', (e) => {
      e.preventDefault();
      uploadArea.classList.remove('dragover');
            
      const files = Array.from(e.dataTransfer.files);
      this.uploadFiles(files);
    });
        
    // File input change
    fileInput.addEventListener('change', (e) => {
      const files = Array.from(e.target.files);
      this.uploadFiles(files);
    });
  },
    
  // Upload files to server
  async uploadFiles(files) {
    const progressContainer = document.getElementById('upload-progress');
    const progressBar = document.getElementById('progress-bar');
    const progressText = document.getElementById('progress-text');
        
    // Validate files
    const validFiles = [];
    for (const file of files) {
      const validation = App.validateFile(file);
      if (validation.valid) {
        validFiles.push(file);
      } else {
        App.showToast(validation.error, 'error');
      }
    }
        
    if (validFiles.length === 0) return;
        
    // Show progress
    progressContainer.style.display = 'block';
    progressBar.style.width = '0%';
    progressText.textContent = 'Uploading files...';
        
    try {
      for (let i = 0; i < validFiles.length; i++) {
        const file = validFiles[i];
        const formData = new FormData();
        formData.append('file', file);
                
        progressText.textContent = `Uploading ${file.name}...`;
                
        // Use the correct endpoint from file_management_features.py
        const response = await fetch('/upload', {
          method: 'POST',
          body: formData
        });
        
        let data;
        try {
          data = await ErrorHandler.safeJsonResponse(response, 'file upload');
        } catch (parseError) {
          console.warn('Failed to parse upload response:', parseError);
          data = { error: 'Failed to parse server response' };
        }
                
        if (response.ok) {
          App.showToast(`${file.name} uploaded successfully`, 'success');
        } else {
          App.showToast(`Failed to upload ${file.name}: ${data.error || data.message || 'Unknown error'}`, 'error');
        }
                
        // Update progress
        const progress = ((i + 1) / validFiles.length) * 100;
        progressBar.style.width = `${progress}%`;
      }
            
      // Refresh file list
      await this.loadFiles();
            
    } catch (error) {
      console.error('Upload error:', error);
      App.showToast('Upload failed: ' + error.message, 'error');
    } finally {
      // Hide progress
      setTimeout(() => {
        progressContainer.style.display = 'none';
      }, 1000);
    }
  },
    
  // Load files from server
  async loadFiles() {
    const uploadedContainer = document.getElementById('uploaded-files-container');
    const processedContainer = document.getElementById('processed-files-container');
    
    if (!uploadedContainer || !processedContainer) return;
        
    try {
      // Use the correct endpoint from file_management_features.py
      const response = await fetch('/files');
      
      let data;
      try {
        data = await ErrorHandler.safeJsonResponse(response, 'loadFiles');
      } catch (parseError) {
        console.warn('Failed to parse files response:', parseError);
        App.showToast('Failed to load files. Please refresh the page.', 'error');
        return;
      }
            
      // Handle both possible response formats
      const files = Array.isArray(data) ? data : (data.files || []);
            
      this.files = files;
      
      // Categorize files
      this.renderFilesByCategory(uploadedContainer, processedContainer);
            
    } catch (error) {
      console.error('Error loading files:', error);
      uploadedContainer.innerHTML = `
                <div class="alert alert--error">
                    <i class="ri-error-warning-line"></i>
                    Failed to load files. Please refresh the page.
                </div>
            `;
    }
  },
  
  // Categorize files into uploaded and processed
  categorizeFiles() {
    const uploaded = [];
    const processed = [];
    
    this.files.forEach(file => {
      // Check if file has been processed (has status or operation_count property)
      // For now, all files go to uploaded since we don't have a processed status field yet
      if (file.status === 'processed' || (file.operation_count && file.operation_count > 0) || file.has_operations) {
        processed.push(file);
      } else {
        uploaded.push(file);
      }
    });
    
    console.log('Files categorized - Uploaded:', uploaded.length, 'Processed:', processed.length);
    return { uploaded, processed };
  },
  
  // Render files by category
  renderFilesByCategory(uploadedContainer, processedContainer) {
    const { uploaded, processed } = this.categorizeFiles();
    
    // Sort by date (newest first) by default
    const sortByDate = (files) => {
      return files.sort((a, b) => new Date(b.upload_date) - new Date(a.upload_date));
    };
    
    // Render uploaded files sorted by date
    this.renderCategoryFiles(uploadedContainer, sortByDate(uploaded), 'uploaded');
    
    // Render processed files sorted by date
    this.renderCategoryFiles(processedContainer, sortByDate(processed), 'processed');
    
    // Update badge count
    this.updateBadges();
  },
  
  // Render files in a specific category
  renderCategoryFiles(container, categoryFiles, category) {
    if (categoryFiles.length === 0) {
      container.innerHTML = `
                <div class="empty-state">
                    <i class="ri-${category === 'uploaded' ? 'cloud-upload-line' : 'check-double-line'} empty-state__icon"></i>
                    <h3 class="empty-state__title">No ${category} files</h3>
                    <p class="empty-state__text">${category === 'uploaded' ? 'Upload your first PDF file to get started' : 'Files will appear here after you perform operations on them'}</p>
                </div>
            `;
      return;
    }
    
    let html = '<div class="files__grid">';
        
    categoryFiles.forEach(file => {
      const isSelected = this.selectedFiles.has(file.id);
      const statusBadge = file.status === 'processed' ? `<span class="file__status-badge">✓ Processed</span>` : '';
      const displayFilename = file.original_filename || file.filename;
      const fileSize = this.formatFileSize(file.file_size || 0);
      
      html += `
                <div class="file__card ${isSelected ? 'file__card--selected' : ''} file__card--${category}" data-id="${file.id}" data-category="${category}">
                    <div class="file__header">
                        <i class="ri-file-pdf-line file__icon"></i>
                        <div class="file__checkbox">
                            <input type="checkbox" id="file-${file.id}" ${isSelected ? 'checked' : ''} 
                                   onchange="Dashboard.toggleFileSelection('${file.id}')">
                            <label for="file-${file.id}" title="Select ${displayFilename}"></label>
                        </div>
                    </div>
                    
                    <div class="file__content">
                        <h3 class="file__name" title="${displayFilename}">${displayFilename}</h3>
                        ${statusBadge}
                        <div class="file__meta">
                            <span class="file__size">${fileSize}</span>
                            ${file.page_count ? `<span class="file__pages">${file.page_count} pages</span>` : ''}
                            <span class="file__date">${this.formatDate(file.upload_date || file.created_at)}</span>
                        </div>
                    </div>
                    
                    <div class="file__actions">
                        <button class="btn btn--outline btn--sm" onclick="Dashboard.downloadFile('${file.id}')">
                            <i class="ri-download-line"></i>
                            <span>Download</span>
                        </button>
                        <button class="btn btn--outline btn--sm" onclick="Dashboard.showFileMenu('${file.id}', event)">
                            <i class="ri-more-line"></i>
                        </button>
                    </div>
                </div>
            `;
    });
        
    html += '</div>';
    container.innerHTML = html;
  },
    
  // Render files in the container
  renderFiles(container) {
    if (this.files.length === 0) {
      container.innerHTML = `
                <div class="empty-state">
                    <i class="ri-file-pdf-line empty-state__icon"></i>
                    <h3 class="empty-state__title">No files yet</h3>
                    <p class="empty-state__text">Upload your first PDF file to get started</p>
                </div>
            `;
      return;
    }
        
    let html = '<div class="files__grid">';
        
    this.files.forEach(file => {
      const isSelected = this.selectedFiles.has(file.id);
      html += `
                <div class="file__card ${isSelected ? 'file__card--selected' : ''}" data-id="${file.id}">
                    <div class="file__header">
                        <i class="ri-file-pdf-line file__icon"></i>
                        <div class="file__checkbox">
                            <input type="checkbox" id="file-${file.id}" ${isSelected ? 'checked' : ''} 
                                   onchange="Dashboard.toggleFileSelection('${file.id}')">
                            <label for="file-${file.id}" title="Select ${file.filename}"></label>
                        </div>
                    </div>
                    
                    <div class="file__content">
                        <h3 class="file__name" title="${file.filename}">${file.filename}</h3>
                        <div class="file__meta">
                            <span class="file__size">${App.formatFileSize(file.filesize || 0)}</span>
                            ${file.page_count ? `<span class="file__pages">${file.page_count} pages</span>` : ''}
                            <span class="file__date">${this.formatDate(file.created_at)}</span>
                        </div>
                    </div>
                    
                    <div class="file__actions">
                        <button class="btn btn--outline btn--sm" onclick="Dashboard.downloadFile('${file.id}')">
                            <i class="ri-download-line"></i>
                            <span>Download</span>
                        </button>
                        <button class="btn btn--outline btn--sm" onclick="Dashboard.showFileMenu('${file.id}', event)">
                            <i class="ri-more-line"></i>
                        </button>
                    </div>
                </div>
            `;
    });
        
    html += '</div>';
        
    // Add bulk actions if files are selected
    if (this.selectedFiles.size > 0) {
      html += this.getBulkActionsHTML();
    }
        
    container.innerHTML = html;
  },
    
  // Get bulk actions HTML
  getBulkActionsHTML() {
    return `
            <div class="bulk-actions">
                <div class="bulk-actions__header">
                    <h3>${this.selectedFiles.size} file(s) selected</h3>
                    <button class="btn btn--outline btn--sm" onclick="Dashboard.clearSelection()">
                        Clear Selection
                    </button>
                </div>
                
                <div class="bulk-actions__buttons">
                    <button class="btn btn--primary" onclick="Dashboard.mergeSelected()" 
                            ${this.selectedFiles.size < 2 ? 'disabled' : ''}>
                        <i class="ri-file-copy-line"></i>
                        Merge Selected
                    </button>
                    <button class="btn btn--danger" onclick="Dashboard.deleteSelected()">
                        <i class="ri-delete-bin-line"></i>
                        Delete Selected
                    </button>
                </div>
            </div>
        `;
  },
    
  // Setup event listeners
  setupEventListeners() {
    // Global keyboard shortcuts
    document.addEventListener('keydown', (e) => {
      // Ctrl/Cmd + A to select all files
      if ((e.ctrlKey || e.metaKey) && e.key === 'a' && this.files.length > 0) {
        e.preventDefault();
        this.selectAllFiles();
      }
            
      // Delete key to delete selected files
      if (e.key === 'Delete' && this.selectedFiles.size > 0) {
        this.deleteSelected();
      }
    });
  },
    
  // Toggle file selection
  toggleFileSelection(fileId) {
    // Get the checkbox element
    const checkbox = document.getElementById(`file-${fileId}`);
    
    if (this.selectedFiles.has(fileId)) {
      this.selectedFiles.delete(fileId);
      if (checkbox) checkbox.checked = false;
    } else {
      this.selectedFiles.add(fileId);
      if (checkbox) checkbox.checked = true;
    }
    
    // Update the card styling without full re-render (more performant)
    const fileCard = document.querySelector(`[data-id="${fileId}"]`);
    if (fileCard) {
      if (this.selectedFiles.has(fileId)) {
        fileCard.classList.add('file__card--selected');
      } else {
        fileCard.classList.remove('file__card--selected');
      }
    }
    
    // Show bulk actions if files are selected
    this.updateBulkActions();
    
    // Log for debugging
    console.log('File selection updated:', {fileId, isSelected: this.selectedFiles.has(fileId), totalSelected: this.selectedFiles.size});
  },
    
  // Select all files
  selectAllFiles() {
    this.files.forEach(file => {
      this.selectedFiles.add(file.id);
    });
        
    const container = document.getElementById('files-container');
    this.renderFiles(container);
  },
    
  // Clear selection
  clearSelection() {
    console.log('clearSelection called');
    this.selectedFiles.clear();
    
    // Update all checkboxes
    const checkboxes = document.querySelectorAll('.file-checkbox');
    checkboxes.forEach(cb => {
      cb.checked = false;
    });
    
    // Update bulk actions visibility
    this.updateBulkActions();
    
    // Re-render files
    const uploadedContainer = document.getElementById('uploaded-files-container');
    const processedContainer = document.getElementById('processed-files-container');
    if (uploadedContainer && processedContainer) {
      this.renderFilesByCategory(uploadedContainer, processedContainer);
    }
  },
  
  // Update bulk actions visibility
  updateBulkActions() {
    const bulkActionsContainer = document.getElementById('bulk-actions-container');
    
    if (!bulkActionsContainer) {
      console.warn('Bulk actions container not found in DOM');
      return;
    }
    
    if (this.selectedFiles.size > 0) {
      bulkActionsContainer.style.display = 'flex';
      bulkActionsContainer.innerHTML = `
        <div class="bulk-actions__info">
          <i class="ri-checkbox-multiple-line"></i>
          <span>${this.selectedFiles.size} file(s) selected</span>
        </div>
        <div class="bulk-actions__buttons">
          <button type="button" class="btn btn--success btn--sm" onclick="Dashboard.downloadSelected()" title="Download all selected files">
            <i class="ri-download-2-line"></i> Download
          </button>
          <button type="button" class="btn btn--primary btn--sm" onclick="Dashboard.mergeSelected()" ${this.selectedFiles.size < 2 ? 'disabled' : ''} title="Merge selected PDFs">
            <i class="ri-file-copy-line"></i> Merge
          </button>
          <button type="button" class="btn btn--danger btn--sm" onclick="Dashboard.deleteSelected()" title="Delete selected files">
            <i class="ri-delete-bin-line"></i> Delete
          </button>
          <button type="button" class="btn btn--outline btn--sm" onclick="Dashboard.clearSelection()" title="Clear selection">
            <i class="ri-close-line"></i> Clear
          </button>
        </div>
      `;
    } else {
      bulkActionsContainer.style.display = 'none';
      bulkActionsContainer.innerHTML = '';
    }
  },
  
  // Download all selected files
  async downloadSelected() {
    console.log('downloadSelected called, selectedFiles:', this.selectedFiles.size);
    
    if (this.selectedFiles.size === 0) {
      App.showToast('No files selected', 'warning');
      return;
    }
    
    App.showToast(`Downloading ${this.selectedFiles.size} file(s)...`, 'info');
    
    // Download each file with a small delay
    const fileIds = Array.from(this.selectedFiles);
    for (let i = 0; i < fileIds.length; i++) {
      setTimeout(() => {
        this.downloadFile(fileIds[i]);
      }, i * 500); // 500ms delay between downloads
    }
  },
  
  downloadFile(fileId) {
    // Show feedback
    App.showToast('Downloading file...', 'info');
    
    // Find the file to get its name and source
    const file = this.files.find(f => f.id === fileId);
    const filename = file ? file.filename : 'file';
    
    // Extract source and actual ID from composite ID (e.g., "upload_1" or "processed_1")
    let source = 'auto';
    let actualId = fileId;
    
    if (file && file.source) {
      source = file.source === 'processed' ? 'processed_files' : 'uploads_file';
      actualId = file.file_id || fileId;
    } else if (typeof fileId === 'string') {
      if (fileId.startsWith('upload_')) {
        source = 'uploads_file';
        actualId = fileId.replace('upload_', '');
      } else if (fileId.startsWith('processed_')) {
        source = 'processed_files';
        actualId = fileId.replace('processed_', '');
      }
    }
    
    // Create a temporary anchor element to trigger download
    const link = document.createElement('a');
    link.href = `/download?id=${actualId}&source=${source}`;
    link.download = filename;
    
    // Add visual feedback on the button
    const downloadBtn = event?.target?.closest('.btn') || document.querySelector(`button[onclick*="downloadFile('${fileId}')"]`);
    if (downloadBtn) {
      downloadBtn.style.opacity = '0.6';
      setTimeout(() => {
        downloadBtn.style.opacity = '1';
      }, 1000);
    }
    
    // Trigger download
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    // Show success feedback
    setTimeout(() => {
      App.showToast(`${filename} downloaded successfully`, 'success');
    }, 500);
  },
  
  // Download file with custom filename
  downloadWithFilename(url, filename) {
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    
    // Show success feedback
    setTimeout(() => {
      App.showToast(`${filename} downloaded successfully`, 'success');
    }, 500);
  },
    
  // Show file context menu
  showFileMenu(fileId, event) {
    event.stopPropagation();
        
    // Create context menu
    const menu = document.createElement('div');
    menu.className = 'context-menu';
    menu.innerHTML = `
            <button class="context-menu__item" onclick="Dashboard.extractText('${fileId}')">
                <i class="ri-text"></i>
                Extract Text
            </button>
            <button class="context-menu__item" onclick="Dashboard.splitFile('${fileId}')">
                <i class="ri-scissors-line"></i>
                Split PDF
            </button>
            <button class="context-menu__item" onclick="Dashboard.rotateFile('${fileId}')">
                <i class="ri-refresh-line"></i>
                Rotate PDF
            </button>
            <button class="context-menu__item context-menu__item--danger" onclick="Dashboard.deleteFile('${fileId}')">
                <i class="ri-delete-bin-line"></i>
                Delete
            </button>
        `;
        
    // Position menu
    menu.style.position = 'fixed';
    menu.style.top = `${event.clientY}px`;
    menu.style.left = `${event.clientX}px`;
    menu.style.zIndex = '1000';
        
    document.body.appendChild(menu);
        
    // Remove menu when clicking outside
    const removeMenu = (e) => {
      if (!menu.contains(e.target)) {
        menu.remove();
        document.removeEventListener('click', removeMenu);
      }
    };
        
    setTimeout(() => {
      document.addEventListener('click', removeMenu);
    }, 10);
  },
    
  // Mark file as processed
  markFileAsProcessed(fileId) {
    const fileRecord = this.files.find(f => f.id === fileId);
    if (fileRecord) {
      fileRecord.status = 'processed';
      fileRecord.has_operations = true;
      if (!fileRecord.operation_count) {
        fileRecord.operation_count = 1;
      } else {
        fileRecord.operation_count++;
      }
      
      // Re-render the file sections
      const uploadedContainer = document.getElementById('uploaded-files-container');
      const processedContainer = document.getElementById('processed-files-container');
      if (uploadedContainer && processedContainer) {
        this.renderFilesByCategory(uploadedContainer, processedContainer);
      }
    }
  },
    
  // Extract text from file
  async extractText(fileId) {
    try {
      const formData = new FormData();
      formData.append('file_id', fileId);
      
      const response = await fetch(`/enhanced/extract-upload`, {
        method: 'POST',
        body: formData
      });
      
      let data;
      try {
        data = await ErrorHandler.safeJsonResponse(response, 'extractText');
      } catch (parseError) {
        console.warn('Failed to parse extract text response:', parseError);
        App.showToast('Error extracting text. Please try again.', 'error');
        return;
      }
            
      if (response.ok) {
        App.showToast('Text extracted successfully', 'success');
        this.markFileAsProcessed(fileId);
        this.loadFiles();
      } else {
        App.showToast(data.error || 'Failed to extract text', 'error');
      }
    } catch (error) {
      App.showToast('Error extracting text: ' + error.message, 'error');
    }
  },
    
  // Split file
  async splitFile(fileId) {
    if (!confirm('This will split the PDF into individual pages. Continue?')) {
      return;
    }
        
    try {
      const formData = new FormData();
      formData.append('file_id', fileId);
      
      const response = await fetch(`/enhanced/split-upload`, {
        method: 'POST',
        body: formData
      });
      
      let data;
      try {
        data = await ErrorHandler.safeJsonResponse(response, 'splitFile');
      } catch (parseError) {
        console.warn('Failed to parse split response:', parseError);
        App.showToast('Error splitting PDF. Please try again.', 'error');
        return;
      }
            
      if (response.ok) {
        App.showToast(data.message || 'PDF split successfully', 'success');
        this.markFileAsProcessed(fileId);
        this.loadFiles();
      } else {
        App.showToast(data.error || 'Failed to split PDF', 'error');
      }
    } catch (error) {
      App.showToast('Error splitting PDF: ' + error.message, 'error');
    }
  },
    
  // Rotate file
  async rotateFile(fileId) {
    const angle = prompt('Enter rotation angle (90, 180, or 270):', '90');
    if (!angle) return;
        
    const parsedAngle = parseInt(angle);
    if (![90, 180, 270].includes(parsedAngle)) {
      App.showToast('Please enter a valid rotation angle (90, 180, or 270)', 'error');
      return;
    }
        
    try {
      const formData = new FormData();
      formData.append('file_id', fileId);
      formData.append('rotation_angle', parsedAngle);
      
      const response = await fetch(`/enhanced/rotate-upload`, {
        method: 'POST',
        body: formData
      });
      
      let data;
      try {
        data = await ErrorHandler.safeJsonResponse(response, 'rotateFile');
      } catch (parseError) {
        console.warn('Failed to parse rotate response:', parseError);
        App.showToast('Error rotating PDF. Please try again.', 'error');
        return;
      }
            
      if (response.ok) {
        App.showToast('PDF rotated successfully', 'success');
        this.markFileAsProcessed(fileId);
        this.loadFiles();
      } else {
        App.showToast(data.error || 'Failed to rotate PDF', 'error');
      }
    } catch (error) {
      App.showToast('Error rotating PDF: ' + error.message, 'error');
    }
  },
    
  // Delete single file
  async deleteFile(fileId) {
    if (!confirm('Are you sure you want to delete this file?')) {
      return;
    }
    
    // Find the file to get source information
    const file = this.files.find(f => f.id === fileId);
    
    // Extract source and actual ID from composite ID
    let source = 'auto';
    let actualId = fileId;
    
    if (file && file.source) {
      source = file.source === 'processed' ? 'processed_files' : 'uploads_file';
      actualId = file.file_id || fileId;
    } else if (typeof fileId === 'string') {
      if (fileId.startsWith('upload_')) {
        source = 'uploads_file';
        actualId = fileId.replace('upload_', '');
      } else if (fileId.startsWith('processed_')) {
        source = 'processed_files';
        actualId = fileId.replace('processed_', '');
      }
    }
        
    try {
      const formData = new FormData();
      formData.append('file_id', actualId);
      formData.append('source', source);
      
      const response = await fetch(`/enhanced/delete`, {
        method: 'POST',
        body: formData
      });
      
      if (response.ok) {
        App.showToast('File deleted successfully', 'success');
        this.loadFiles();
      } else {
        let data;
        try {
          data = await ErrorHandler.safeJsonResponse(response, 'deleteFile');
        } catch (parseError) {
          console.warn('Failed to parse delete response:', parseError);
          data = { error: 'Failed to delete file' };
        }
        App.showToast(data.error || 'Failed to delete file', 'error');
      }
    } catch (error) {
      App.showToast('Error deleting file: ' + error.message, 'error');
    }
  },
    
  // Merge selected files
  async mergeSelected() {
    if (this.selectedFiles.size < 2) {
      App.showToast('Please select at least 2 files to merge', 'error');
      return;
    }
    
    App.showToast('Merging files...', 'info');
        
    try {
      // Convert composite file IDs to actual IDs with source info
      const formData = new FormData();
      
      // Process file IDs to extract actual IDs and sources
      const fileInfos = Array.from(this.selectedFiles).map(fileId => {
        const file = this.files.find(f => f.id === fileId);
        
        let source = 'auto';
        let actualId = fileId;
        
        if (file && file.source) {
          source = file.source === 'processed' ? 'processed_files' : 'uploads_file';
          actualId = file.file_id || fileId;
        } else if (typeof fileId === 'string') {
          if (fileId.startsWith('upload_')) {
            source = 'uploads_file';
            actualId = fileId.replace('upload_', '');
          } else if (fileId.startsWith('processed_')) {
            source = 'processed_files';
            actualId = fileId.replace('processed_', '');
          }
        }
        
        return { id: actualId, source: source };
      });
      
      // Add processed file info as JSON
      formData.append('file_ids', JSON.stringify(fileInfos.map(f => f.id)));
      formData.append('file_sources', JSON.stringify(fileInfos.map(f => f.source)));
      
      if (fileInfos.length < 2) {
        App.showToast('Unable to merge selected files. File information missing.', 'error');
        return;
      }
      
      const response = await fetch('/enhanced/merge-upload', {
        method: 'POST',
        body: formData
      });
      
      let data;
      try {
        data = await ErrorHandler.safeJsonResponse(response, 'mergeSelected');
      } catch (parseError) {
        console.warn('Failed to parse merge response:', parseError);
        App.showToast('Error merging files. Please try again.', 'error');
        return;
      }
            
      if (response.ok) {
        App.showToast('Files merged successfully', 'success');
        if (data.download_url) {
          window.location.href = data.download_url;
        } else {
          // Refresh file list to show the merged result
          this.clearSelection();
          this.loadFiles();
        }
      } else {
        App.showToast(data.error || 'Failed to merge files', 'error');
      }
    } catch (error) {
      App.showToast('Error merging files: ' + error.message, 'error');
    }
  },
    
  // Delete selected files
  async deleteSelected() {
    if (this.selectedFiles.size === 0) {
      App.showToast('No files selected', 'warning');
      return;
    }
        
    const count = this.selectedFiles.size;
    if (!confirm(`Are you sure you want to delete ${count} file(s)? This action cannot be undone.`)) {
      return;
    }
    
    App.showToast(`Deleting ${count} file(s)...`, 'info');
        
    try {
      let successCount = 0;
      let errorCount = 0;
      
      // Delete each file using the correct endpoint with file_id and source
      for (const fileId of this.selectedFiles) {
        try {
          // Find the file to get source information
          const file = this.files.find(f => f.id === fileId);
          
          // Extract source and actual ID from composite ID
          let source = 'auto';
          let actualId = fileId;
          
          if (file && file.source) {
            source = file.source === 'processed' ? 'processed_files' : 'uploads_file';
            actualId = file.file_id || fileId;
          } else if (typeof fileId === 'string') {
            if (fileId.startsWith('upload_')) {
              source = 'uploads_file';
              actualId = fileId.replace('upload_', '');
            } else if (fileId.startsWith('processed_')) {
              source = 'processed_files';
              actualId = fileId.replace('processed_', '');
            }
          }
          
          const formData = new FormData();
          formData.append('file_id', actualId);
          formData.append('source', source);
          
          const response = await fetch(`/enhanced/delete`, {
            method: 'POST',
            body: formData
          });
          
          if (response.ok) {
            successCount++;
          } else {
            errorCount++;
          }
        } catch (e) {
          console.error('Error deleting file:', fileId, e);
          errorCount++;
        }
      }
      
      if (errorCount === 0) {
        App.showToast(`${successCount} file(s) deleted successfully`, 'success');
      } else if (successCount > 0) {
        App.showToast(`Deleted ${successCount} file(s), ${errorCount} failed`, 'warning');
      } else {
        App.showToast(`Failed to delete files`, 'error');
      }
      
      this.clearSelection();
      this.loadFiles();
            
    } catch (error) {
      App.showToast('Error deleting files: ' + error.message, 'error');
    }
  },
    
  // Refresh files
  async refreshFiles() {
    await this.loadFiles();
    App.showToast('Files refreshed', 'success');
  },
    
  // Filter files based on search query
  filterFiles(category = null) {
    const searchInputId = category ? `file-search-${category}` : 'file-search';
    const searchInput = document.getElementById(searchInputId);
    if (!searchInput) return;
    
    const searchQuery = searchInput.value.toLowerCase().trim();
    
    if (category) {
      // Filter specific category
      this.filterCategory(category, searchQuery);
    } else {
      // Filter both categories
      this.filterCategory('uploaded', searchQuery);
      this.filterCategory('processed', searchQuery);
    }
  },
  
  // Filter a specific category
  filterCategory(category, searchQuery) {
    const containerId = `${category}-files-container`;
    const container = document.getElementById(containerId);
    if (!container) return;
    
    const fileCards = container.querySelectorAll('.file__card');
    let visibleCount = 0;
    
    fileCards.forEach(card => {
      const filename = card.querySelector('.file__name')?.textContent.toLowerCase() || '';
      const isVisible = filename.includes(searchQuery);
      
      if (isVisible) {
        card.style.display = 'grid';
        visibleCount++;
      } else {
        card.style.display = 'none';
      }
    });
    
    // Show empty state if no files match
    const grid = container.querySelector('.files__grid');
    if (visibleCount === 0 && this.files.length > 0) {
      // Check if empty state already exists
      let emptyState = container.querySelector('.search-empty-state');
      if (!emptyState) {
        emptyState = document.createElement('div');
        emptyState.className = 'search-empty-state empty-state';
        emptyState.innerHTML = `
          <i class="ri-search-x-line empty-state__icon"></i>
          <h3 class="empty-state__title">No files found</h3>
          <p class="empty-state__text">No files match your search: "${searchQuery}"</p>
        `;
        grid.parentNode.insertBefore(emptyState, grid);
      }
      grid.style.display = 'none';
    } else {
      // Hide empty state if results are found
      const emptyState = container.querySelector('.search-empty-state');
      if (emptyState) {
        emptyState.style.display = 'none';
      }
      if (grid) {
        grid.style.display = 'grid';
      }
    }
  },

  // Format date
  formatDate(dateString) {
    if (!dateString) return 'Unknown';
        
    const date = new Date(dateString);
    const now = new Date();
    const diffTime = Math.abs(now - date);
    const diffDays = Math.ceil(diffTime / (1000 * 60 * 60 * 24));
        
    if (diffDays === 1) {
      return 'Today';
    } else if (diffDays === 2) {
      return 'Yesterday';
    } else if (diffDays <= 7) {
      return `${diffDays - 1} days ago`;
    } else {
      return date.toLocaleDateString();
    }
  }
};

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
  Dashboard.init();
});

// Make Dashboard available globally
window.Dashboard = Dashboard;