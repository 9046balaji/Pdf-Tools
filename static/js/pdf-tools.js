/**
 * PDF Tools functionality
 * Handles file uploads, processing, and tool-specific operations
 */

const PDFTools = {
  // Current files for processing
  files: new Map(),
  
  // Track which tools have been initialized to prevent duplicate listeners
  initializedTools: new Set(),
    
  // Initialize tool-specific functionality
  initTool(toolName) {
    console.log(`\n=== initTool("${toolName}") called ===`);
    console.log(`Current PDFTools.files.size: ${this.files.size}`);
    
    // CRITICAL FIX: Check if tool is already initialized to prevent duplicate event listeners
    if (this.initializedTools.has(toolName)) {
      console.log(`⚠️  Tool "${toolName}" already initialized - SKIPPING to prevent duplicate listeners`);
      return;
    }
    
    console.log(`✓ First time initializing "${toolName}" - setting up listeners`);
    this.initializedTools.add(toolName);
    
    // Add a small delay to ensure DOM is ready
    setTimeout(() => {
      console.log(`Setting up upload section for ${toolName}...`);
      
      // Initialize the new dual-mode upload section (replaces old setupFileUpload)
      this.initializeUploadSection(toolName);
      
      // Verify elements exist after setup
      const dropzone = document.getElementById(`${toolName}-dropzone`);
      const fileInput = document.getElementById(`${toolName}-file-input`);
      const executeButton = document.getElementById(`${toolName}-execute`);
      console.log(`Dropzone found: ${dropzone ? 'YES' : 'NO'}`);
      console.log(`File input found: ${fileInput ? 'YES' : 'NO'}`);
      console.log(`Execute button found: ${executeButton ? 'YES' : 'NO'}`);
        
      // Setup tool-specific functionality
      switch (toolName) {
      case 'merge':
        this.initMergeTool();
        break;
      case 'split':
        this.initSplitTool();
        break;
      case 'compress':
        this.initCompressTool();
        console.log(`Compress tool initialized`);
        break;
      case 'extract':
        this.initExtractTool();
        break;
      case 'rotate':
        this.initRotateTool();
        break;
      case 'convert':
        this.initConvertTool();
        break;
      case 'watermark':
        this.initWatermarkTool();
        break;
      case 'protect':
        this.initProtectTool();
        break;
      case 'unlock':
        this.initUnlockTool();
        break;
      case 'sign':
        this.initSignTool();
        break;
      case 'add-text':
        this.initAddTextTool();
        break;
      case 'fill-forms':
        this.initFillFormsTool();
        break;
      case 'annotate':
        this.initAnnotateTool();
        break;
      case 'redact':
        this.initRedactTool();
        break;
      case 'page-numbers':
        this.initPageNumbersTool();
        break;
      case 'compare':
        this.initCompareTool();
        break;
      case 'repair':
        this.initRepairTool();
        break;
      case 'organize':
        this.initOrganizeTool();
        break;
      case 'extract-pages':
        this.initExtractPagesTool();
        break;
      case 'remove-pages':
        this.initRemovePagesTool();
        break;
      case 'word-to-pdf':
        this.initWordToPdfTool();
        break;
      case 'powerpoint-to-pdf':
        this.initPowerpointToPdfTool();
        break;
      case 'excel-to-pdf':
        this.initExcelToPdfTool();
        break;
      case 'html-to-pdf':
        this.initHtmlToPdfTool();
        break;
      case 'pdf-to-powerpoint':
        this.initPdfToPowerpointTool();
        break;
      case 'ipynb-to-pdf':
        this.initIpynbToPdfTool();
        break;
      case 'ipynb-to-docx':
        this.initIpynbToDocxTool();
        break;
      case 'py-to-ipynb':
        this.initPyToIpynbTool();
        break;
      case 'py-to-pdf':
        this.initPyToPdfTool();
        break;
      case 'ipynb-to-py':
        this.initIpynbToPyTool();
        break;
      case 'py-to-docx':
        this.initPyToDocxTool();
        break;
      case 'workflow':
        this.initWorkflowTool();
        break;
      case 'bulk':
        this.initBulkTool();
        break;
      case 'compress-image':
        this.initCompressImageTool();
        break;
      case 'resize-image':
        this.initResizeImageTool();
        break;
      case 'crop-image':
        this.initCropImageTool();
        break;
      case 'convert-image':
        this.initConvertImageTool();
        break;
      }
    }, 50);  // Small delay to ensure DOM is ready
  },
    
  // Initialize UploadSectionHandler for dual-mode (upload new / use existing) file selection
  initializeUploadSection(toolName) {
    const uploadSectionElement = document.getElementById(`${toolName}-upload-section`);
    if (!uploadSectionElement) {
      console.log(`No upload-section found for ${toolName}, skipping UploadSectionHandler`);
      return;
    }

    console.log(`Initializing upload section for ${toolName}`);
    
    // Setup upload mode (direct file upload)
    this.setupUploadMode(toolName);
    
    // Setup select mode (database file selection)
    this.setupSelectMode(toolName);
  },

  // Setup upload mode - direct file uploads
  setupUploadMode(toolName) {
    const dropzone = document.getElementById(`${toolName}-dropzone`);
    const fileInput = document.getElementById(`${toolName}-file-input`);
    const browseBtn = document.getElementById(`${toolName}-browse-btn`);
    const clearBtn = document.getElementById(`${toolName}-clear-btn`);

    if (!dropzone || !fileInput) {
      console.warn(`Upload mode elements not found for ${toolName}`);
      return;
    }

    console.log(`Setting up upload mode for ${toolName}`);

    // Browse button
    if (browseBtn) {
      browseBtn.addEventListener('click', () => {
        fileInput.click();
      });
    }

    // File input change
    fileInput.addEventListener('change', (e) => {
      const files = Array.from(e.target.files);
      if (files.length > 0) {
        console.log(`Files selected via input: ${files.map(f => f.name).join(', ')}`);
        this.handleFiles(files, toolName);
      }
    });

    // Clear button
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        fileInput.value = '';
        this.files.clear();
        const executeBtn = document.getElementById(`${toolName}-execute`);
        if (executeBtn) {
          executeBtn.disabled = true;
          executeBtn.classList.add('disabled');
        }
        
        // Remove visual indicator
        const uploadSection = document.getElementById(`${toolName}-upload-section`);
        if (uploadSection) {
          const indicator = uploadSection.querySelector('.file-selection-indicator');
          if (indicator) indicator.remove();
        }
        
        console.log(`Upload cleared for ${toolName}`);
      });
    }

    // Dropzone drag & drop
    dropzone.addEventListener('dragover', (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.add('dragover');
    });

    dropzone.addEventListener('dragleave', (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('dragover');
    });

    dropzone.addEventListener('drop', (e) => {
      e.preventDefault();
      e.stopPropagation();
      dropzone.classList.remove('dragover');
      
      const files = Array.from(e.dataTransfer.files);
      if (files.length > 0) {
        console.log(`Files dropped: ${files.map(f => f.name).join(', ')}`);
        this.handleFiles(files, toolName);
        // Update file input to show files were selected
        fileInput.files = e.dataTransfer.files;
      }
    });

    // Click on dropzone to browse
    dropzone.addEventListener('click', () => {
      fileInput.click();
    });
  },

  // Setup select mode - database file selection
  setupSelectMode(toolName) {
    const uploadModeBtn = document.getElementById(`${toolName}-upload-mode-btn`);
    const selectModeBtn = document.getElementById(`${toolName}-select-mode-btn`);
    const uploadModeContainer = document.getElementById(`${toolName}-upload-mode`);
    const selectModeContainer = document.getElementById(`${toolName}-select-mode`);
    const fileSearch = document.getElementById(`${toolName}-file-search`);
    const sourceFilter = document.getElementById(`${toolName}-source-filter`);
    const refreshBtn = document.getElementById(`${toolName}-refresh-files-btn`);
    const useSelectedBtn = document.getElementById(`${toolName}-use-selected-btn`);
    const clearSelectionBtn = document.getElementById(`${toolName}-clear-selection-btn`);
    const databaseFilesList = document.getElementById(`${toolName}-database-files-list`);

    if (!uploadModeBtn || !selectModeBtn || !uploadModeContainer || !selectModeContainer) {
      console.warn(`Select mode elements not fully found for ${toolName}`);
      return;
    }

    console.log(`Setting up select mode for ${toolName}`);

    // Mode toggle
    uploadModeBtn.addEventListener('click', () => {
      uploadModeBtn.classList.add('mode-toggle-btn--active');
      selectModeBtn.classList.remove('mode-toggle-btn--active');
      uploadModeContainer.style.display = 'block';
      selectModeContainer.style.display = 'none';
      console.log(`Switched to upload mode: ${toolName}`);
    });

    selectModeBtn.addEventListener('click', () => {
      selectModeBtn.classList.add('mode-toggle-btn--active');
      uploadModeBtn.classList.remove('mode-toggle-btn--active');
      uploadModeContainer.style.display = 'none';
      selectModeContainer.style.display = 'block';
      this.loadDatabaseFiles(toolName);
      console.log(`Switched to select mode: ${toolName}`);
    });

    // Search & filter
    if (fileSearch) {
      fileSearch.addEventListener('keyup', () => {
        this.filterDatabaseFiles(toolName);
      });
    }

    if (sourceFilter) {
      sourceFilter.addEventListener('change', () => {
        console.log(`Source filter changed for ${toolName}, reloading files...`);
        this.loadDatabaseFiles(toolName);
      });
    }

    // Refresh button
    if (refreshBtn) {
      refreshBtn.addEventListener('click', () => {
        console.log(`Refreshing database files for ${toolName}`);
        this.loadDatabaseFiles(toolName);
      });
    }

    // Use selected button
    if (useSelectedBtn) {
      useSelectedBtn.addEventListener('click', () => {
        this.useDatabaseFilesSelection(toolName);
      });
    }

    // Clear selection button
    if (clearSelectionBtn) {
      clearSelectionBtn.addEventListener('click', () => {
        const checkboxes = databaseFilesList.querySelectorAll('input[type="checkbox"]');
        checkboxes.forEach(cb => cb.checked = false);
        this.updateSelectionCounter(toolName);
        useSelectedBtn.disabled = true;
      });
    }
  },

  // Load database files with improved performance
  async loadDatabaseFiles(toolName) {
    const loadingDiv = document.getElementById(`${toolName}-database-files-loading`);
    const emptyDiv = document.getElementById(`${toolName}-database-files-empty`);
    const filesList = document.getElementById(`${toolName}-database-files-list`);
    const sourceFilter = document.getElementById(`${toolName}-source-filter`);

    if (!filesList) return;

    if (loadingDiv) loadingDiv.style.display = 'block';
    if (emptyDiv) emptyDiv.style.display = 'none';
    
    // Use DocumentFragment for batch DOM operations (faster than appendChild in loop)
    const fragment = document.createDocumentFragment();
    filesList.innerHTML = '';

    try {
      // Get the selected source filter value
      const source = sourceFilter ? sourceFilter.value : 'uploaded';
      
      // Build API URL with source parameter - add reasonable limit
      const limit = 100;
      const apiUrl = `/api/database-files?source=${encodeURIComponent(source)}&limit=${limit}`;
      
      const response = await fetch(apiUrl);
      if (!response.ok) throw new Error('Failed to load files');

      const data = await response.json();
      let files = data.files || [];

      // Define which file types each tool accepts
      const toolFileFilters = {
        compress: ['.pdf'],
        merge: ['.pdf'],
        watermark: ['.pdf'],
        protect: ['.pdf'],
        split: ['.pdf'],
        extract: ['.pdf'],
        rotate: ['.pdf'],
        convert: ['.pdf', '.docx', '.xlsx', '.pptx', '.txt', '.jpg', '.png', '.jpeg']
      };

      // Get accepted extensions for this tool
      const acceptedExtensions = toolFileFilters[toolName] || ['.pdf'];

      // Filter files by extension - only show compatible files for this operation
      const filteredFiles = files.filter(file => {
        const fileName = file.filename || file.name || '';
        const ext = '.' + fileName.split('.').pop().toLowerCase();
        return acceptedExtensions.includes(ext);
      });

      if (loadingDiv) loadingDiv.style.display = 'none';

      if (filteredFiles.length === 0) {
        if (emptyDiv) {
          emptyDiv.style.display = 'block';
          emptyDiv.textContent = `No compatible files found (accepts: ${acceptedExtensions.join(', ')})`;
        }
        return;
      }

      // Helper function for formatting file size
      const formatFileSize = (bytes) => {
        if (bytes === 0) return '0 B';
        const k = 1024;
        const sizes = ['B', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
      };

      // Render filtered files using DocumentFragment (single reflow instead of one per item)
      filteredFiles.forEach(file => {
        const item = document.createElement('div');
        item.className = 'database-file-item';
        const fileName = file.filename || file.name || 'Unknown file';
        const fileSize = file.file_size || file.size || 0;
        const fileDate = file.upload_date || file.processing_date || file.created_at || file.date || 'N/A';
        const source = file.source || 'unknown';
        
        item.innerHTML = `
          <div class="database-file-item__checkbox-wrapper">
            <input type="checkbox" class="file-checkbox database-file-item__checkbox" data-file-id="${file.id}" data-file-name="${this.escapeHtml(fileName)}">
            <span class="database-file-item__checkbox-label">Select</span>
          </div>
          <div class="database-file-item__content">
            <div class="database-file-item__header">
              <i class="ri-file-pdf-line database-file-item__icon"></i>
              <div class="database-file-item__title-wrap">
                <div class="database-file-item__name">${this.escapeHtml(fileName)}</div>
                <div class="database-file-item__badge" title="${source}">${source}</div>
              </div>
            </div>
            <div class="database-file-item__footer">
              <span class="database-file-item__size" title="${fileSize} bytes">
                <i class="ri-hard-drive-2-line"></i> ${formatFileSize(fileSize)}
              </span>
              <span class="database-file-item__date" title="${fileDate}">
                <i class="ri-calendar-line"></i> ${fileDate.split('T')[0] || fileDate}
              </span>
            </div>
          </div>
        `;

        // Add checkbox listener
        const checkbox = item.querySelector('.file-checkbox');
        checkbox.addEventListener('change', () => {
          this.updateSelectionCounter(toolName);
        });
        
        fragment.appendChild(item);
      });

      // Append all items at once (single DOM operation)
      filesList.appendChild(fragment);

      console.log(`Loaded ${filteredFiles.length} compatible database files for ${toolName} (filtered from ${files.length} total)`);
    } catch (error) {
      console.error(`Error loading database files for ${toolName}:`, error);
      if (loadingDiv) loadingDiv.style.display = 'none';
      if (emptyDiv) {
        emptyDiv.style.display = 'block';
        emptyDiv.textContent = 'Error loading files. Please try again.';
      }
    }
  },

  // Filter database files
  filterDatabaseFiles(toolName) {
    const fileSearch = document.getElementById(`${toolName}-file-search`);
    const sourceFilter = document.getElementById(`${toolName}-source-filter`);
    const filesList = document.getElementById(`${toolName}-database-files-list`);

    if (!filesList) return;

    const searchTerm = (fileSearch?.value || '').toLowerCase();
    const items = filesList.querySelectorAll('.database-file-item');

    items.forEach(item => {
      const name = item.querySelector('.file-name').textContent.toLowerCase();
      const matches = name.includes(searchTerm);
      item.style.display = matches ? 'flex' : 'none';
    });
  },

  // Update selection counter
  updateSelectionCounter(toolName) {
    const filesList = document.getElementById(`${toolName}-database-files-list`);
    const counter = document.getElementById(`${toolName}-selected-count`);
    const useSelectedBtn = document.getElementById(`${toolName}-use-selected-btn`);

    if (!filesList || !counter) return;

    const checkedCount = filesList.querySelectorAll('input[type="checkbox"]:checked').length;
    counter.textContent = checkedCount;
    
    if (useSelectedBtn) {
      useSelectedBtn.disabled = checkedCount === 0;
    }
  },

  // Use selected database files
  useDatabaseFilesSelection(toolName) {
    const filesList = document.getElementById(`${toolName}-database-files-list`);
    if (!filesList) return;

    const checkedBoxes = filesList.querySelectorAll('input[type="checkbox"]:checked');
    const selectedFiles = Array.from(checkedBoxes).map(cb => ({
      id: cb.dataset.fileId,
      name: cb.dataset.fileName
    }));

    if (selectedFiles.length === 0) {
      App.showToast('Please select at least one file', 'error');
      return;
    }

    console.log(`Selected ${selectedFiles.length} database file(s) for ${toolName}`, selectedFiles);

    // Store selected files
    this.files.clear();
    this.files.set(`${toolName}-db-selected`, {
      isDatabase: true,
      files: selectedFiles
    });

    // Enable execute button
    const executeButton = document.getElementById(`${toolName}-execute`);
    if (executeButton) {
      executeButton.disabled = false;
    }

    App.showToast(`${selectedFiles.length} file(s) selected`, 'success');
  },

  // Helper to escape HTML
  escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  },
  
  // Setup image upload area (for watermark images, signatures, etc)
  setupImageUpload(uploadAreaId, fileInputId, acceptTypes = 'image/*') {
    const uploadArea = document.getElementById(uploadAreaId);
    const fileInput = document.getElementById(fileInputId);
    
    if (!uploadArea || !fileInput) {
      console.warn(`Image upload elements not found: ${uploadAreaId}, ${fileInputId}`);
      return;
    }
    
    console.log(`Setting up image upload for: ${uploadAreaId}`);
    
    // Click to upload
    uploadArea.addEventListener('click', () => {
      console.log(`Image upload area clicked: ${uploadAreaId}`);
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
      console.log(`Images dropped on ${uploadAreaId}: ${files.length} file(s)`);
      
      files.forEach(file => {
        if (file.type.startsWith('image/')) {
          fileInput.files = new DataTransfer().items.add(file);
          console.log(`✓ Image selected: ${file.name}`);
        } else {
          console.warn(`⚠ File rejected (not an image): ${file.name}`);
          App.showToast(`${file.name} is not an image file`, 'error');
        }
      });
    });
  },
    
  // Handle selected files
  handleFiles(files, toolName) {
    console.log(`\n=== handleFiles() called ===`);
    console.log(`Tool: ${toolName}, Files selected: ${files.length}`);
    
    const fileList = document.getElementById(`${toolName}-file-list`);
    const executeButton = document.getElementById(`${toolName}-execute`);
    const fileNameDisplay = document.getElementById(`${toolName}-file-name-display`);
        
    // For single-file tools: clear previous files (merge, compare, bulk support multiple)
    const multiFileTools = ['merge', 'compare', 'bulk'];
    if (!multiFileTools.includes(toolName)) {
      console.log(`Single-file tool detected (${toolName}): clearing previous files`);
      this.files.clear();
    }
    
    let successCount = 0;
    let failureCount = 0;
    
    // Define allowed file types for each tool
    const allowedFileTypes = {
      'word-to-pdf': ['.docx', '.doc'],
      'powerpoint-to-pdf': ['.pptx', '.ppt'],
      'excel-to-pdf': ['.xlsx', '.xls'],
      'html-to-pdf': ['.html', '.htm'],
      'pdf-to-powerpoint': ['.pdf']
    };
    
    // Get allowed extensions for this tool (default to PDF for other tools)
    const toolExtensions = allowedFileTypes[toolName] || ['.pdf'];
    
    // Validate and add files
    files.forEach((file, index) => {
      console.log(`\nProcessing file ${index + 1}/${files.length}: ${file.name}`);
      
      // Check if file has correct extension for this tool
      const fileName = file.name.toLowerCase();
      const hasAllowedExtension = toolExtensions.some(ext => fileName.endsWith(ext));
      
      if (!hasAllowedExtension) {
        console.warn(`  ❌ File rejected (wrong type): ${file.name} with type: "${file.type}"`);
        const expectedTypes = toolExtensions.join(', ');
        App.showToast(`${file.name} is not a valid file. Expected: ${expectedTypes}`, 'error');
        failureCount++;
        return;
      }
      
      // Check file size (50MB limit)
      const maxSize = 50 * 1024 * 1024;
      if (file.size > maxSize) {
        console.warn(`  ❌ File rejected (too large): ${file.name} (${file.size} bytes > ${maxSize} bytes)`);
        App.showToast(`${file.name} exceeds 50MB size limit`, 'error');
        failureCount++;
        return;
      }
      
      // Store with unique key to avoid duplicates
      const key = `${file.name}-${Date.now()}-${index}`;
      this.files.set(key, file);
      console.log(`  ✓ File added to PDFTools.files`);
      console.log(`    Name: ${file.name}`);
      console.log(`    Size: ${(file.size / 1024 / 1024).toFixed(2)} MB`);
      console.log(`    Type: ${file.type || 'auto-detected'}`);
      console.log(`    Key: ${key}`);
      successCount++;
    });
    
    console.log(`\n📊 File processing summary:`);
    console.log(`  ✓ Successfully added: ${successCount} file(s)`);
    console.log(`  ❌ Failed: ${failureCount} file(s)`);
    console.log(`  📦 Total in PDFTools.files: ${this.files.size} file(s)`);
    console.log(`  File keys: ${Array.from(this.files.keys()).join(', ')}`);
    
    // Show visual feedback in multiple places
    if (successCount > 0) {
      // Show toast notification
      if (successCount === 1) {
        const file = Array.from(this.files.values())[0];
        App.showToast(`✅ File selected: ${file.name}`, 'success');
      } else {
        App.showToast(`✅ ${successCount} files selected`, 'success');
      }
      
      // Show file count indicator in upload section
      const uploadSection = document.getElementById(`${toolName}-upload-section`);
      if (uploadSection) {
        // Remove old indicator if exists
        const oldIndicator = uploadSection.querySelector('.file-selection-indicator');
        if (oldIndicator) oldIndicator.remove();
        
        // Add new indicator
        const indicator = document.createElement('div');
        indicator.className = 'file-selection-indicator';
        indicator.style.cssText = `
          background: #10b981;
          color: white;
          padding: 12px 16px;
          border-radius: 6px;
          margin-top: 12px;
          display: flex;
          align-items: center;
          gap: 8px;
          font-weight: 500;
        `;
        
        const file = Array.from(this.files.values())[0];
        const fileSize = (file.size / 1024 / 1024).toFixed(2);
        indicator.innerHTML = `
          <i class="ri-check-circle-line" style="font-size: 18px;"></i>
          <div>
            <div>${successCount} file(s) selected</div>
            <div style="font-size: 12px; opacity: 0.9;">${file.name} (${fileSize} MB)</div>
          </div>
        `;
        
        uploadSection.appendChild(indicator);
      }
    }
        
    // Update file list display (old structure for backward compatibility)
    if (fileList) {
      this.updateFileList(fileList, toolName);
    }
        
    // Enable/disable execute button based on files
    if (executeButton) {
      const shouldEnable = this.files.size > 0;
      executeButton.disabled = !shouldEnable;
      console.log(`\n🔘 Execute button: ${shouldEnable ? '✓ ENABLED' : '❌ DISABLED'} (${this.files.size} files ready)`);
      
      if (shouldEnable) {
        executeButton.classList.remove('disabled');
      } else {
        executeButton.classList.add('disabled');
      }
    }
  },
    
  // Update file list display
  updateFileList(container, toolName) {
    if (this.files.size === 0) {
      container.innerHTML = '';
      return;
    }
        
    let html = '';
    this.files.forEach((file, fileName) => {
      html += `
                <div class="file__item">
                    <div class="file__info">
                        <i class="ri-file-pdf-line file__icon"></i>
                        <div class="file__details">
                            <h4>${fileName}</h4>
                            <p>${App.formatFileSize(file.size)}</p>
                        </div>
                    </div>
                    <div class="file__actions">
                        <button class="btn btn--outline btn--sm" onclick="PDFTools.removeFile('${fileName}', '${toolName}')">
                            <i class="ri-delete-bin-line"></i>
                        </button>
                    </div>
                </div>
            `;
    });
        
    container.innerHTML = html;
  },
    
  // Remove file from list
  removeFile(fileName, toolName) {
    this.files.delete(fileName);
    const fileList = document.getElementById(`${toolName}-file-list`);
    const executeButton = document.getElementById(`${toolName}-execute`);
        
    this.updateFileList(fileList, toolName);
        
    if (executeButton) {
      executeButton.disabled = this.files.size === 0;
    }
  },
    
  // Initialize merge tool
  initMergeTool() {
    const executeButton = document.getElementById('merge-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeMerge();
      });
    }
  },
    
  // Initialize split tool
  initSplitTool() {
    const executeButton = document.getElementById('split-execute');
    const splitMethod = document.getElementById('split-method');
    const pageRangesGroup = document.getElementById('page-ranges-group');
        
    if (splitMethod && pageRangesGroup) {
      splitMethod.addEventListener('change', () => {
        pageRangesGroup.style.display = 
                    splitMethod.value === 'ranges' ? 'block' : 'none';
      });
    }
        
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeSplit();
      });
    }
  },
    
  // Initialize compress tool
  initCompressTool() {
    const executeButton = document.getElementById('compress-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeCompress();
      });
    }
  },
    
  // Initialize extract tool
  initExtractTool() {
    const executeButton = document.getElementById('extract-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeExtract();
      });
    }
  },
    
  // Initialize rotate tool
  initRotateTool() {
    const executeButton = document.getElementById('rotate-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeRotate();
      });
    }
  },
    
  // Initialize convert tool
  initConvertTool() {
    const executeButton = document.getElementById('convert-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeConvert();
      });
    }
  },
    
  // Initialize watermark tool
  initWatermarkTool() {
    const executeButton = document.getElementById('watermark-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeWatermark();
      });
    }
    
    // Setup range slider event listeners for font size display
    const fontSizeInput = document.getElementById('watermark-font-size');
    const fontSizeValue = document.getElementById('font-size-value');
    if (fontSizeInput && fontSizeValue) {
      fontSizeInput.addEventListener('input', (e) => {
        fontSizeValue.textContent = e.target.value + 'pt';
      });
    }
    
    // Setup range slider event listeners for opacity display
    const opacityInput = document.getElementById('watermark-opacity');
    const opacityValue = document.getElementById('opacity-value');
    if (opacityInput && opacityValue) {
      opacityInput.addEventListener('input', (e) => {
        opacityValue.textContent = e.target.value + '%';
      });
    }
    
    // Setup watermark type selector to toggle between text and image
    const watermarkTypeSelect = document.getElementById('watermark-type');
    if (watermarkTypeSelect) {
      watermarkTypeSelect.addEventListener('change', (e) => {
        const type = e.target.value;
        document.getElementById('text-watermark-group').style.display = type === 'text' ? 'block' : 'none';
        document.getElementById('image-watermark-group').style.display = type === 'image' ? 'block' : 'none';
      });
    }
    
    // Setup image upload for watermark
    this.setupImageUpload('watermark-image-upload', 'watermark-image', 'image/*');
  },
    
  // Initialize protect tool
  initProtectTool() {
    const executeButton = document.getElementById('protect-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeProtect();
      });
    }
  },
    
  // Initialize unlock tool
  initUnlockTool() {
    const executeButton = document.getElementById('unlock-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeUnlock();
      });
    }
  },
    
  // Initialize sign tool
  initSignTool() {
    // Upload section already initialized in initTool() - don't call again to avoid duplicate listeners
    
    const executeButton = document.getElementById('sign-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeSign();
      });
    }
    
    // Setup signature type selector
    const signatureTypeSelect = document.getElementById('signature-type');
    if (signatureTypeSelect) {
      signatureTypeSelect.addEventListener('change', (e) => {
        const type = e.target.value;
        document.getElementById('draw-signature-group').style.display = type === 'draw' ? 'block' : 'none';
        document.getElementById('type-signature-group').style.display = type === 'type' ? 'block' : 'none';
        document.getElementById('image-signature-group').style.display = type === 'image' ? 'block' : 'none';
      });
    }
    
    // Setup canvas drawing for signature pad
    const canvas = document.getElementById('signature-pad');
    const clearButton = document.getElementById('clear-signature');
    
    if (canvas) {
      const ctx = canvas.getContext('2d');
      let isDrawing = false;
      
      // Set canvas background to white
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      
      canvas.addEventListener('mousedown', (e) => {
        isDrawing = true;
        const rect = canvas.getBoundingClientRect();
        ctx.beginPath();
        ctx.moveTo(e.clientX - rect.left, e.clientY - rect.top);
      });
      
      canvas.addEventListener('mousemove', (e) => {
        if (isDrawing) {
          const rect = canvas.getBoundingClientRect();
          ctx.lineTo(e.clientX - rect.left, e.clientY - rect.top);
          ctx.stroke();
        }
      });
      
      canvas.addEventListener('mouseup', () => {
        isDrawing = false;
      });
      
      canvas.addEventListener('mouseout', () => {
        isDrawing = false;
      });
      
      // Touch events for mobile
      canvas.addEventListener('touchstart', (e) => {
        e.preventDefault();
        isDrawing = true;
        const rect = canvas.getBoundingClientRect();
        const touch = e.touches[0];
        ctx.beginPath();
        ctx.moveTo(touch.clientX - rect.left, touch.clientY - rect.top);
      });
      
      canvas.addEventListener('touchmove', (e) => {
        e.preventDefault();
        if (isDrawing) {
          const rect = canvas.getBoundingClientRect();
          const touch = e.touches[0];
          ctx.lineTo(touch.clientX - rect.left, touch.clientY - rect.top);
          ctx.stroke();
        }
      });
      
      canvas.addEventListener('touchend', () => {
        isDrawing = false;
      });
    }
    
    // Setup clear button
    if (clearButton && canvas) {
      clearButton.addEventListener('click', () => {
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#FFFFFF';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
      });
    }
    
    // Setup typed signature preview
    const typedSigInput = document.getElementById('typed-signature');
    const typedSigPreview = document.getElementById('typed-signature-preview');
    if (typedSigInput && typedSigPreview) {
      typedSigInput.addEventListener('input', (e) => {
        typedSigPreview.textContent = e.target.value;
        typedSigPreview.style.fontFamily = 'cursive';
        typedSigPreview.style.fontSize = '24px';
      });
    }
    
    // Setup image upload for signature
    this.setupImageUpload('signature-image-upload', 'signature-image', 'image/*');
  },
  
  // Reset sign tool form
  resetSignTool() {
    // Clear canvas
    const canvas = document.getElementById('signature-pad');
    if (canvas) {
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#FFFFFF';
      ctx.fillRect(0, 0, canvas.width, canvas.height);
    }
    
    // Clear typed signature
    const typedInput = document.getElementById('typed-signature');
    if (typedInput) {
      typedInput.value = '';
    }
    const typedPreview = document.getElementById('typed-signature-preview');
    if (typedPreview) {
      typedPreview.textContent = '';
    }
    
    // Clear signature image upload
    const sigImageInput = document.getElementById('signature-image');
    if (sigImageInput) {
      sigImageInput.value = '';
    }
    
    // Reset signature type to draw
    const sigTypeSelect = document.getElementById('signature-type');
    if (sigTypeSelect) {
      sigTypeSelect.value = 'draw';
      document.getElementById('draw-signature-group').style.display = 'block';
      document.getElementById('type-signature-group').style.display = 'none';
      document.getElementById('image-signature-group').style.display = 'none';
    }
    
    console.log('✓ Sign tool form reset');
  },
  
  // Reset watermark tool form
  resetWatermarkTool() {
    // Clear watermark text
    const watermarkTextInput = document.getElementById('watermark-text');
    if (watermarkTextInput) {
      watermarkTextInput.value = '';
    }
    
    // Clear watermark image
    const watermarkImageInput = document.getElementById('watermark-image');
    if (watermarkImageInput) {
      watermarkImageInput.value = '';
    }
    
    // Reset watermark type to text
    const watermarkTypeSelect = document.getElementById('watermark-type');
    if (watermarkTypeSelect) {
      watermarkTypeSelect.value = 'text';
      document.getElementById('text-watermark-group').style.display = 'block';
      document.getElementById('image-watermark-group').style.display = 'none';
    }
    
    // Reset font size and opacity to defaults
    const fontSizeInput = document.getElementById('watermark-font-size');
    if (fontSizeInput) {
      fontSizeInput.value = '24';
      document.getElementById('font-size-value').textContent = '24pt';
    }
    
    const opacityInput = document.getElementById('watermark-opacity');
    if (opacityInput) {
      opacityInput.value = '50';
      document.getElementById('opacity-value').textContent = '50%';
    }
    
    console.log('✓ Watermark tool form reset');
  },
  
  // Generic reset tool form
  resetToolForm(toolName) {
    if (toolName === 'sign') {
      this.resetSignTool();
    } else if (toolName === 'watermark') {
      this.resetWatermarkTool();
    } else {
      // Generic reset for other tools - clear common form inputs
      const formInputs = document.querySelectorAll(`#${toolName}-content input[type="text"], #${toolName}-content input[type="number"], #${toolName}-content textarea, #${toolName}-content select`);
      formInputs.forEach(input => {
        if (input.type === 'checkbox' || input.type === 'radio') {
          input.checked = false;
        } else {
          input.value = '';
        }
      });
      console.log(`✓ ${toolName} tool form reset`);
    }
  },
    
  // Initialize add text tool
  initAddTextTool() {
    const executeButton = document.getElementById('add-text-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeAddText();
      });
    }
  },
    
  // Initialize fill forms tool
  initFillFormsTool() {
    const executeButton = document.getElementById('fill-forms-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeFillForms();
      });
    }
  },
    
  // Initialize annotate tool
  initAnnotateTool() {
    const executeButton = document.getElementById('annotate-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeAnnotate();
      });
    }
  },
    
  // Initialize redact tool
  initRedactTool() {
    const executeButton = document.getElementById('redact-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeRedact();
      });
    }
  },
    
  // Initialize page numbers tool
  initPageNumbersTool() {
    const executeButton = document.getElementById('page-numbers-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePageNumbers();
      });
    }
  },
    
  // Initialize compare tool
  initCompareTool() {
    const executeButton = document.getElementById('compare-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeCompare();
      });
    }
  },
    
  // Initialize repair tool
  initRepairTool() {
    const executeButton = document.getElementById('repair-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeRepair();
      });
    }
  },
    
  // Initialize organize tool
  initOrganizeTool() {
    const executeButton = document.getElementById('organize-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeOrganize();
      });
    }
  },
    
  // Initialize extract pages tool
  initExtractPagesTool() {
    const executeButton = document.getElementById('extract-pages-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeExtractPages();
      });
    }
  },
    
  // Initialize remove pages tool
  initRemovePagesTool() {
    const executeButton = document.getElementById('remove-pages-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeRemovePages();
      });
    }
  },
    
  // Initialize Word to PDF tool
  initWordToPdfTool() {
    const executeButton = document.getElementById('word-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeWordToPdf();
      });
    }
  },
    
  // Initialize PowerPoint to PDF tool
  initPowerpointToPdfTool() {
    const executeButton = document.getElementById('powerpoint-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePowerpointToPdf();
      });
    }
  },
    
  // Initialize Excel to PDF tool
  initExcelToPdfTool() {
    const executeButton = document.getElementById('excel-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeExcelToPdf();
      });
    }
  },
    
  // Initialize HTML to PDF tool
  initHtmlToPdfTool() {
    const executeButton = document.getElementById('html-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeHtmlToPdf();
      });
    }
  },
    
  // Initialize PDF to PowerPoint tool
  initPdfToPowerpointTool() {
    const executeButton = document.getElementById('pdf-to-powerpoint-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePdfToPowerpoint();
      });
    }
  },
    
  // Initialize IPYNB to PDF tool
  initIpynbToPdfTool() {
    const executeButton = document.getElementById('ipynb-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeIpynbToPdf();
      });
    }
  },
    
  // Initialize IPYNB to DOCX tool
  initIpynbToDocxTool() {
    const executeButton = document.getElementById('ipynb-to-docx-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeIpynbToDocx();
      });
    }
  },
    
  // Initialize PY to IPYNB tool
  initPyToIpynbTool() {
    const executeButton = document.getElementById('py-to-ipynb-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePyToIpynb();
      });
    }
  },
    
  // Initialize PY to PDF tool
  initPyToPdfTool() {
    const executeButton = document.getElementById('py-to-pdf-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePyToPdf();
      });
    }
  },
    
  // Initialize IPYNB to PY tool
  initIpynbToPyTool() {
    const executeButton = document.getElementById('ipynb-to-py-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeIpynbToPy();
      });
    }
  },
    
  // Initialize PY to DOCX tool
  initPyToDocxTool() {
    const executeButton = document.getElementById('py-to-docx-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executePyToDocx();
      });
    }
  },
    
  // Initialize workflow tool
  initWorkflowTool() {
    const executeButton = document.getElementById('workflow-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeWorkflow();
      });
    }
  },
    
  // Initialize bulk tool
  initBulkTool() {
    const executeButton = document.getElementById('bulk-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeBulk();
      });
    }
  },
    
  // Initialize compress image tool
  initCompressImageTool() {
    const executeButton = document.getElementById('compress-image-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeCompressImage();
      });
    }
  },
    
  // Initialize resize image tool
  initResizeImageTool() {
    const executeButton = document.getElementById('resize-image-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeResizeImage();
      });
    }
  },
    
  // Initialize crop image tool
  initCropImageTool() {
    const executeButton = document.getElementById('crop-image-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeCropImage();
      });
    }
  },
    
  // Initialize convert image tool
  initConvertImageTool() {
    const executeButton = document.getElementById('convert-image-execute');
    if (executeButton) {
      executeButton.addEventListener('click', () => {
        this.executeConvertImage();
      });
    }
  },
    
  // Execute merge operation with improved error handling
  async executeMerge() {
    console.log(`\n=== executeMerge() called ===`);
    
    // Calculate actual file count (for uploaded files, count Map entries; for database files, count array length)
    let actualFileCount = 0;
    let hasDatabase = false;
    let databaseFileCount = 0;
    
    this.files.forEach((entry) => {
      if (entry.isDatabase && entry.files) {
        hasDatabase = true;
        databaseFileCount = entry.files.length;
        actualFileCount += databaseFileCount;
      } else if (entry instanceof File || entry.size !== undefined) {
        // Regular file upload
        actualFileCount++;
      }
    });
    
    // For uploaded files, also count those not wrapped in isDatabase object
    this.files.forEach((entry) => {
      if (!entry.isDatabase && !entry.files) {
        // This is a raw File object
        actualFileCount++;
      }
    });
    
    if (actualFileCount < 2) {
      console.error(`❌ Not enough files: found ${actualFileCount}, need at least 2`);
      App.showToast('Please select at least 2 files to merge', 'error');
      return;
    }
    
    console.log(`✓ Merge operation: ${actualFileCount} files selected`);
    
    // Check if using database files
    const firstEntry = Array.from(this.files.values())[0];
    if (firstEntry.isDatabase && firstEntry.files && firstEntry.files.length > 0) {
      // Handle database file selection for merge
      console.log('Using database files for merge');
      const fileIds = firstEntry.files.map(f => f.id);
      
      const formData = new FormData();
      // Send file_ids as JSON string (backend expects it this way)
      formData.append('file_ids', JSON.stringify(fileIds));
      formData.append('operation', 'merge');
      
      console.log(`Sending ${fileIds.length} file IDs to merge endpoint:`, fileIds);
      await this.processFiles(formData, 'Merging PDFs...', 'merge');
      return;
    }
        
    const formData = new FormData();
    let fileCount = 0;
    this.files.forEach((file, key) => {
      console.log(`  Appending file ${fileCount + 1}: ${file.name} (${file.size} bytes)`);
      formData.append('files', file);
      fileCount++;
    });
    
    console.log(`✓ All ${fileCount} files appended to FormData under 'files' key`);
    formData.append('operation', 'merge');
        
    await this.processFiles(formData, 'Merging PDFs...');
  },
    
  // Execute split operation with improved error handling
  async executeSplit() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to split', 'error');
      return;
    }
        
    const splitMethod = document.getElementById('split-method').value;
    const pageRanges = document.getElementById('page-ranges').value;
        
    if (splitMethod === 'ranges' && !pageRanges.trim()) {
      App.showToast('Please specify page ranges', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for split');
      const databaseFileId = fileEntry.files[0].id;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'split');
      formData.append('split_method', splitMethod);
      if (pageRanges) {
        formData.append('page_ranges', pageRanges);
      }
      
      await this.processFiles(formData, 'Splitting PDF...', 'split');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'split');
    formData.append('split_method', splitMethod);
    if (pageRanges) {
      formData.append('page_ranges', pageRanges);
    }
        
    await this.processFiles(formData, 'Splitting PDF...');
  },
    
  // Execute compress operation with improved error handling
  async executeCompress() {
    console.log(`\n=== executeCompress() called ===`);
    console.log(`PDFTools.files.size: ${this.files.size}`);
    console.log(`Files stored:`, Array.from(this.files.entries()).map(([k, v]) => `${k}: ${v.name || 'database file'}`));
    
    if (this.files.size === 0) {
      console.error('❌ No files in PDFTools.files! Check if file selection event fired.');
      App.showToast('Please select a file to compress', 'error');
      return;
    }
    
    if (this.files.size > 1) {
      console.warn('⚠️  Compress operation requires exactly 1 file, but found ' + this.files.size);
      App.showToast('Please select only one file to compress', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for compression');
      const databaseFileId = fileEntry.files[0].id;
      const compressionLevel = document.getElementById('compression-level')?.value || 'medium';
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'compress');
      formData.append('compression_level', compressionLevel);
      
      await this.processFiles(formData, 'Compressing PDF...', 'compress');
      return;
    }
    
    // Check authentication status before attempting compression
    try {
      console.log('Checking authentication status...');
      const authCheckResponse = await fetch('/api/auth/status', {
        method: 'GET',
        credentials: 'include'
      });
      
      if (!authCheckResponse.ok || authCheckResponse.status === 401) {
        console.warn('Authentication check failed - user not authenticated');
        App.showToast('Please log in first to compress PDFs', 'error');
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
        return;
      }
      
      const authStatus = await authCheckResponse.json().catch(() => ({}));
      console.log('Auth status:', authStatus);
      
    } catch (authError) {
      console.warn('Could not verify authentication:', authError);
      // Continue anyway - the actual compress endpoint will handle auth
    }
        
    const compressionLevel = document.getElementById('compression-level')?.value || 'medium';
    console.log(`Compression level: ${compressionLevel}`);
    
    // For the enhanced compress endpoint, we need to send file_key in JSON
    // First, we need to upload the file and get its key
    const file = fileEntry;
    
    // Get CSRF token from meta tag
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
    console.log(`CSRF token available: ${!!csrfToken}`);
    
    // Upload the file first to get its key
    const uploadFormData = new FormData();
    uploadFormData.append('file', file);
    // Add CSRF token to FormData as well for form uploads
    if (csrfToken) {
      uploadFormData.append('csrf_token', csrfToken);
    }
    
    try {
      console.log('Uploading file to get file_key...');
      
      const headers = {};
      // Add CSRF token to headers as well
      if (csrfToken) {
        headers['X-CSRFToken'] = csrfToken;
      }
      
      const uploadResponse = await fetch('/upload', {
        method: 'POST',
        body: uploadFormData,
        headers: headers,
        credentials: 'include' // Include credentials for authentication
      });
      
      // Check if response is HTML (authentication error)
      const contentType = uploadResponse.headers.get('content-type') || '';
      if (!contentType.includes('application/json')) {
        const responseText = await uploadResponse.text();
        console.error('Upload returned non-JSON response:', responseText.substring(0, 500));
        
        // Check if it's a redirect to login
        if (responseText.includes('login') || uploadResponse.status === 401 || uploadResponse.status === 403) {
          throw new Error('Authentication required. Please log in first.');
        }
        throw new Error('Server error or unexpected response format');
      }
      
      if (!uploadResponse.ok) {
        const errorData = await uploadResponse.json().catch(() => ({}));
        throw new Error(`Upload failed: ${errorData.error || uploadResponse.status}`);
      }
      
      const uploadData = await uploadResponse.json();
      // The upload endpoint returns file.filename as the file key
      const fileKey = uploadData.file.filename;
      console.log(`Got file key: ${fileKey}`);
      
      // Now call the enhanced compress endpoint with file_key
      const compressData = {
        file_key: fileKey,
        compression_level: compressionLevel
      };
      
      console.log(`Calling enhanced compress with data:`, compressData);
      
      const response = await fetch('/enhanced/compress', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(csrfToken ? { 'X-CSRFToken': csrfToken } : {})
        },
        body: JSON.stringify(compressData),
        credentials: 'include' // Include credentials for authentication
      });
      
      // Check if response is HTML (authentication error)
      const responseContentType = response.headers.get('content-type') || '';
      if (!responseContentType.includes('application/json')) {
        const responseText = await response.text();
        console.error('Compress returned non-JSON response:', responseText.substring(0, 500));
        
        // Check if it's a redirect to login
        if (responseText.includes('login') || response.status === 401 || response.status === 403) {
          throw new Error('Authentication required. Please log in first.');
        }
        throw new Error('Server error or unexpected response format');
      }
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || `Compression failed: ${response.status}`);
      }
      
      const data = await response.json();
      console.log(`Compression response:`, data);
      
      if (data.success) {
        App.showToast('PDF compressed successfully!', 'success');
        // Handle download
        if (data.result && data.result.filename) {
          setTimeout(() => {
            console.log(`Starting automatic download...`);
            // Use the direct download endpoint for processed files
            this.downloadWithRetry(`/pdf/download/${encodeURIComponent(data.result.filename)}`);
          }, 500);
        }
        // Close modal after short delay
        setTimeout(() => {
          App.closeModal();
        }, 2000);
      } else {
        throw new Error(data.error || 'Compression failed');
      }
    } catch (error) {
      console.error('Compression error details:', {
        message: error.message,
        stack: error.stack,
        type: error.constructor.name
      });
      
      // Provide more specific error messages
      let userMessage = 'Compression failed';
      
      if (error.message.includes('Authentication')) {
        userMessage = 'Your session has expired. Please log in again.';
        // Redirect to login after a short delay
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
      } else if (error.message.includes('Server error') || error.message.includes('unexpected response')) {
        userMessage = 'Server error occurred. Please try again or contact support.';
      } else if (error.message.includes('Upload failed')) {
        userMessage = 'File upload failed. Please check your connection and try again.';
      } else if (error.message.includes('file key')) {
        userMessage = 'Failed to process uploaded file. Please try uploading again.';
      } else {
        userMessage = error.message || 'Compression failed. Please try again.';
      }
      
      console.log(`Showing user error: ${userMessage}`);
      App.showToast(`Error: ${userMessage}`, 'error');
      this.displayError(userMessage, 'File Processing');
    }
  },
    
  // Execute extract operation with improved error handling
  async executeExtract() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to extract text from', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for extract');
      const databaseFileId = fileEntry.files[0].id;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'extract_text');
      
      await this.processFiles(formData, 'Extracting text...', 'extract');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'extract_text');
        
    await this.processFiles(formData, 'Extracting text...');
  },
    
  // Execute rotate operation with improved error handling
  async executeRotate() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to rotate', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for rotate');
      const databaseFileId = fileEntry.files[0].id;
      const rotationAngle = document.getElementById('rotation-angle').value;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'rotate');
      formData.append('rotation_angle', rotationAngle);
      
      await this.processFiles(formData, 'Rotating PDF...', 'rotate');
      return;
    }
        
    const rotationAngle = document.getElementById('rotation-angle').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'rotate');
    formData.append('rotation_angle', rotationAngle);
        
    await this.processFiles(formData, 'Rotating PDF...');
  },
    
  // Execute convert operation with improved error handling
  async executeConvert() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to convert', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for convert');
      const databaseFileId = fileEntry.files[0].id;
      const outputFormat = document.getElementById('output-format').value;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('output_format', outputFormat);
      
      await this.processFiles(formData, 'Converting PDF...', 'convert');
      return;
    }
        
    const outputFormat = document.getElementById('output-format').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'convert');
    formData.append('output_format', outputFormat);
        
    await this.processFiles(formData, 'Converting PDF...');
  },

  /**
   * Execute async conversion - Submit to background and let user navigate away
   */
  async executeConvertAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to convert', 'error');
      return;
    }

    const outputFormat = document.getElementById('output-format').value;
    const file = Array.from(this.files.values())[0];

    try {
      // Submit task to parallel queue - runs concurrently with other tasks
      const taskId = await window.ParallelTaskQueueManager.submitTask('convert', file, {
        format: outputFormat
      });
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Conversion queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async conversion:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async merge - Submit to background with parallel processing
   */
  async executeMergeAsync() {
    if (this.files.size < 2) {
      App.showToast('Please select at least 2 files to merge', 'error');
      return;
    }

    const files = Array.from(this.files.values());

    try {
      // Submit merge task to parallel queue
      const taskId = await window.ParallelTaskQueueManager.submitTask('merge', files);
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Merge queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async merge:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async compress - Submit to background with parallel processing
   */
  async executeCompressAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to compress', 'error');
      return;
    }

    const compressionLevel = document.getElementById('compression-level')?.value || 'balanced';
    const file = Array.from(this.files.values())[0];

    try {
      // Submit compress task to parallel queue
      const taskId = await window.ParallelTaskQueueManager.submitTask('compress', file, {
        level: compressionLevel
      });
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Compression queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async compress:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async rotate - Submit to background with parallel processing
   */
  async executeRotateAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to rotate', 'error');
      return;
    }

    const rotationAngle = document.getElementById('rotation-angle')?.value || '90';
    const file = Array.from(this.files.values())[0];

    try {
      // Submit rotate task to parallel queue
      const taskId = await window.ParallelTaskQueueManager.submitTask('rotate', file, {
        angle: parseInt(rotationAngle)
      });
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Rotation queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async rotate:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async split - Submit to background with parallel processing
   */
  async executeSplitAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to split', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];

    try {
      // Submit split task to parallel queue
      const taskId = await window.ParallelTaskQueueManager.submitTask('split', file);
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Split queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async split:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async extract text - Submit to background with parallel processing
   */
  async executeExtractAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to extract text from', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];

    try {
      // Submit extract text task to parallel queue
      const taskId = await window.ParallelTaskQueueManager.submitTask('extract', file);
      
      // Close the dialog
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) {
        dialog.close();
      }

      App.showToast(`✅ Text extraction queued! Check the task queue panel.`, 'success');
    } catch (error) {
      console.error('Error in async extract:', error);
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async watermark - Submit to background
   */
  async executeWatermarkAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];
    const watermarkText = document.getElementById('watermark-text')?.value || 'Watermark';
    const opacity = parseFloat(document.getElementById('watermark-opacity')?.value || 0.3);
    const fontSize = parseInt(document.getElementById('watermark-font-size')?.value || 60);

    try {
      await window.ParallelTaskQueueManager.submitTask('watermark', file, {
        text: watermarkText,
        opacity: opacity,
        fontSize: fontSize
      });
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Watermark queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async protect - Submit to background
   */
  async executeProtectAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];
    const ownerPassword = document.getElementById('owner-password')?.value || '';
    const userPassword = document.getElementById('user-password')?.value || '';

    try {
      await window.ParallelTaskQueueManager.submitTask('protect', file, {
        ownerPassword: ownerPassword,
        userPassword: userPassword
      });
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Protection queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async unlock - Submit to background
   */
  async executeUnlockAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];
    const password = document.getElementById('pdf-password')?.value || '';

    try {
      await window.ParallelTaskQueueManager.submitTask('unlock', file, {
        password: password
      });
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Unlock queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async add text - Submit to background
   */
  async executeAddTextAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];
    const text = document.getElementById('add-text-input')?.value || '';
    const x = parseInt(document.getElementById('text-position-x')?.value || 100);
    const y = parseInt(document.getElementById('text-position-y')?.value || 100);
    const fontSize = parseInt(document.getElementById('text-font-size')?.value || 12);

    try {
      await window.ParallelTaskQueueManager.submitTask('add-text', file, {
        text: text,
        x: x,
        y: y,
        fontSize: fontSize
      });
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Text addition queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async repair - Submit to background
   */
  async executeRepairAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];

    try {
      await window.ParallelTaskQueueManager.submitTask('repair', file);
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Repair queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async compare - Submit to background
   */
  async executeCompareAsync() {
    if (this.files.size < 2) {
      App.showToast('Please select exactly 2 files to compare', 'error');
      return;
    }

    const files = Array.from(this.files.values()).slice(0, 2);

    try {
      await window.ParallelTaskQueueManager.submitTask('compare', files);
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Comparison queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },

  /**
   * Execute async extract pages - Submit to background
   */
  async executeExtractPagesAsync() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file', 'error');
      return;
    }

    const file = Array.from(this.files.values())[0];
    const pages = document.getElementById('pages-to-extract')?.value || '1';

    try {
      await window.ParallelTaskQueueManager.submitTask('extract-pages', file, {
        pages: pages
      });
      
      const dialog = document.getElementById('pdf-tools-dialog');
      if (dialog) dialog.close();
      App.showToast(`✅ Page extraction queued!`, 'success');
    } catch (error) {
      App.showToast(`Error: ${error.message}`, 'error');
    }
  },
    
  // Execute watermark operation
  async executeWatermark() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to add watermark', 'error');
      return;
    }
    
    // Safely get DOM elements with null checks
    const watermarkInput = document.getElementById('watermark-text');
    const opacityInput = document.getElementById('watermark-opacity');
    const fontSizeInput = document.getElementById('watermark-font-size');
    
    if (!watermarkInput) {
      App.showToast('Watermark text field not found', 'error');
      console.error('Missing element: watermark-text');
      return;
    }
    if (!opacityInput) {
      App.showToast('Watermark opacity field not found', 'error');
      console.error('Missing element: watermark-opacity');
      return;
    }
    if (!fontSizeInput) {
      App.showToast('Watermark font size field not found', 'error');
      console.error('Missing element: watermark-font-size');
      return;
    }
    
    const watermarkText = watermarkInput.value;
    const opacity = opacityInput.value;
    const fontSize = fontSizeInput.value;
        
    if (!watermarkText.trim()) {
      App.showToast('Please enter watermark text', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for watermark');
      const databaseFileId = fileEntry.files[0].id;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'watermark_pdf');
      formData.append('watermark_text', watermarkText);
      formData.append('watermark_opacity', opacity);
      formData.append('watermark_font_size', fontSize);
      
      await this.processFiles(formData, 'Adding watermark...', 'watermark');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'watermark_pdf');
    formData.append('watermark_text', watermarkText);
    formData.append('watermark_opacity', opacity);
    formData.append('watermark_font_size', fontSize);
        
    await this.processFiles(formData, 'Adding watermark...');
  },
    
  // Execute protect operation
  async executeProtect() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to protect', 'error');
      return;
    }
    
    // Safely get DOM elements with null checks
    const userPasswordInput = document.getElementById('user-password');
    const ownerPasswordInput = document.getElementById('owner-password');
    
    if (!userPasswordInput) {
      App.showToast('User password field not found', 'error');
      console.error('Missing element: user-password');
      return;
    }
    if (!ownerPasswordInput) {
      App.showToast('Owner password field not found', 'error');
      console.error('Missing element: owner-password');
      return;
    }
    
    const userPassword = userPasswordInput.value;
    const ownerPassword = ownerPasswordInput.value;
        
    if (!userPassword) {
      App.showToast('Please enter a user password', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for protect');
      const databaseFileId = fileEntry.files[0].id;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'protect_pdf');
      formData.append('user_password', userPassword);
      if (ownerPassword) {
        formData.append('owner_password', ownerPassword);
      }
      
      await this.processFiles(formData, 'Protecting PDF...', 'protect');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'protect_pdf');
    formData.append('user_password', userPassword);
    if (ownerPassword) {
      formData.append('owner_password', ownerPassword);
    }
        
    await this.processFiles(formData, 'Protecting PDF...');
  },
    
  // Execute unlock operation
  async executeUnlock() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to unlock', 'error');
      return;
    }
        
    const password = document.getElementById('unlock-password').value;
        
    if (!password) {
      App.showToast('Please enter the password', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'unlock_pdf');
    formData.append('password', password);
        
    await this.processFiles(formData, 'Unlocking PDF...');
  },
    
  // Execute sign operation
  async executeSign() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to sign', 'error');
      return;
    }
    
    const signatureType = document.getElementById('signature-type').value;
    const signaturePosition = document.getElementById('signature-position').value;
    
    let signatureData = null;
    
    // Get signature data based on type
    if (signatureType === 'draw') {
      const canvas = document.getElementById('signature-pad');
      if (!canvas.toDataURL) {
        App.showToast('Canvas API not supported', 'error');
        return;
      }
      const canvasContent = canvas.toDataURL('image/png');
      // Check if canvas is empty (all pixels are the same as background)
      if (canvasContent === 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAZAAAADICAYAAADed7rOAAAA+ElEQVR4nO3BMQEAAADCoPVPbQhfoAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAD4Nz6QiAGGAP5DUP2TxyegAQB+y4dsBJCCAALACgAKACgAoAKACgAqAKgAoAKACgAqAKgAoAKACgAqAKgAoAKACgAqAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKACgAoAKgAoAKgAoAKgAoAKgAoAKgAoAKgAoAKgAoAKgAoAKgD8vfx7Hah4AtgAAAAAAElFTkSuQmCC' || 
          canvasContent.includes('base64,iVBORw0KGgoAAAANSUhEUg')) {
        App.showToast('Please draw a signature first', 'error');
        return;
      }
      signatureData = canvasContent;
    } else if (signatureType === 'type') {
      const typedSig = document.getElementById('typed-signature').value;
      if (!typedSig.trim()) {
        App.showToast('Please type your signature', 'error');
        return;
      }
      signatureData = typedSig;
    } else if (signatureType === 'image') {
      const sigImageInput = document.getElementById('signature-image');
      if (!sigImageInput.files || !sigImageInput.files[0]) {
        App.showToast('Please select a signature image', 'error');
        return;
      }
      signatureData = sigImageInput.files[0];
    }
    
    if (!signatureData) {
      App.showToast('Please provide a signature', 'error');
      return;
    }
    
    // Check if using database files
    const fileEntry = Array.from(this.files.values())[0];
    if (fileEntry.isDatabase && fileEntry.files && fileEntry.files.length > 0) {
      // Handle database file selection
      console.log('Using database file for signing');
      const databaseFileId = fileEntry.files[0].id;
      
      const formData = new FormData();
      formData.append('file_id', databaseFileId);
      formData.append('operation', 'add_signature');
      formData.append('signature_type', signatureType);
      formData.append('signature_position', signaturePosition);
      
      if (signatureType === 'draw') {
        formData.append('signature_data', signatureData);
      } else if (signatureType === 'type') {
        formData.append('signature_text', signatureData);
      } else if (signatureType === 'image') {
        formData.append('signature_image', signatureData);
      }
      
      await this.processFiles(formData, 'Adding signature...', 'sign');
      return;
    }
    
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'add_signature');
    formData.append('signature_type', signatureType);
    formData.append('signature_position', signaturePosition);
    
    if (signatureType === 'draw') {
      formData.append('signature_data', signatureData);
    } else if (signatureType === 'type') {
      formData.append('signature_text', signatureData);
    } else if (signatureType === 'image') {
      formData.append('signature_image', signatureData);
    }
    
    await this.processFiles(formData, 'Adding signature...');
  },
    
  // Execute add text operation
  async executeAddText() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to add text', 'error');
      return;
    }
        
    const pageNumber = document.getElementById('add-text-page').value;
    const text = document.getElementById('add-text-content').value;
    const xCoord = document.getElementById('add-text-x').value;
    const yCoord = document.getElementById('add-text-y').value;
    const fontSize = document.getElementById('add-text-font-size').value;
        
    if (!pageNumber || !text || !xCoord || !yCoord) {
      App.showToast('Please enter all text parameters', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'edit_pdf_add_text');
    formData.append('page_num', pageNumber);
    formData.append('text', text);
    formData.append('x', xCoord);
    formData.append('y', yCoord);
    formData.append('font_size', fontSize);
        
    await this.processFiles(formData, 'Adding text to PDF...');
  },
    
  // Execute fill forms operation
  async executeFillForms() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to fill forms', 'error');
      return;
    }
        
    const fieldData = document.getElementById('form-field-data').value;
        
    if (!fieldData) {
      App.showToast('Please enter form field data', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(fieldData);
    } catch (e) {
      App.showToast('Invalid JSON in form field data', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'fill_pdf_forms');
    formData.append('field_data', fieldData);
        
    await this.processFiles(formData, 'Filling PDF forms...');
  },
    
  // Execute annotate operation
  async executeAnnotate() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to annotate', 'error');
      return;
    }
        
    const pageNumber = document.getElementById('annotate-page').value;
    const annotationType = document.getElementById('annotation-type').value;
    const annotationParams = document.getElementById('annotation-params').value;
        
    if (!pageNumber || !annotationType || !annotationParams) {
      App.showToast('Please enter all annotation parameters', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(annotationParams);
    } catch (e) {
      App.showToast('Invalid JSON in annotation parameters', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'annotate_pdf');
    formData.append('page_num', pageNumber);
    formData.append('annotation_type', annotationType);
    formData.append('params', annotationParams);
        
    await this.processFiles(formData, 'Annotating PDF...');
  },
    
  // Execute redact operation
  async executeRedact() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to redact', 'error');
      return;
    }
        
    const pageNumber = document.getElementById('redact-page').value;
    const redactionAreas = document.getElementById('redact-areas').value;
        
    if (!pageNumber || !redactionAreas) {
      App.showToast('Please enter all redaction parameters', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(redactionAreas);
    } catch (e) {
      App.showToast('Invalid JSON in redaction areas', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'redact_pdf');
    formData.append('page_num', pageNumber);
    formData.append('redactions', redactionAreas);
        
    await this.processFiles(formData, 'Redacting PDF...');
  },
    
  // Execute page numbers operation
  async executePageNumbers() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to add page numbers', 'error');
      return;
    }
        
    const startNumber = document.getElementById('page-numbers-start').value;
    const position = document.getElementById('page-numbers-position').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'add_page_numbers');
    if (startNumber) {
      formData.append('start', startNumber);
    }
    if (position) {
      formData.append('position', position);
    }
        
    await this.processFiles(formData, 'Adding page numbers...');
  },
    
  // Execute compare operation
  async executeCompare() {
    if (this.files.size !== 2) {
      App.showToast('Please select exactly two files to compare', 'error');
      return;
    }
        
    const fileKeys = Array.from(this.files.keys());
    const file1Key = fileKeys[0];
    const file2Key = fileKeys[1];
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'compare_pdfs');
    formData.append('file1_key', file1Key);
    formData.append('file2_key', file2Key);
        
    await this.processFiles(formData, 'Comparing PDFs...');
  },
    
  // Execute repair operation
  async executeRepair() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to repair', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'repair_pdf');
        
    await this.processFiles(formData, 'Repairing PDF...');
  },
    
  // Execute organize operation
  async executeOrganize() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to organize', 'error');
      return;
    }
        
    const pageOrder = document.getElementById('organize-page-order').value;
        
    if (!pageOrder) {
      App.showToast('Please enter page order', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(pageOrder);
    } catch (e) {
      App.showToast('Invalid JSON in page order', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'organize_pdf');
    formData.append('page_order', pageOrder);
        
    await this.processFiles(formData, 'Organizing PDF pages...');
  },
    
  // Execute extract pages operation
  async executeExtractPages() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to extract pages from', 'error');
      return;
    }
        
    const pages = document.getElementById('extract-pages-list').value;
        
    if (!pages) {
      App.showToast('Please enter pages to extract', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(pages);
    } catch (e) {
      App.showToast('Invalid JSON in pages list', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'extract_pages');
    formData.append('pages', pages);
        
    await this.processFiles(formData, 'Extracting pages...');
  },
    
  // Execute remove pages operation
  async executeRemovePages() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file to remove pages from', 'error');
      return;
    }
        
    const pagesToRemove = document.getElementById('remove-pages-list').value;
        
    if (!pagesToRemove) {
      App.showToast('Please enter pages to remove', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(pagesToRemove);
    } catch (e) {
      App.showToast('Invalid JSON in pages to remove', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'remove_pages');
    formData.append('pages_to_remove', pagesToRemove);
        
    await this.processFiles(formData, 'Removing pages...');
  },
    
  // Execute Word to PDF operation
  async executeWordToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Word document', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'word_to_pdf');
        
    await this.processFiles(formData, 'Converting Word to PDF...');
  },
    
  // Execute PowerPoint to PDF operation
  async executePowerpointToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one PowerPoint presentation', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'powerpoint_to_pdf');
        
    await this.processFiles(formData, 'Converting PowerPoint to PDF...');
  },
    
  // Execute Excel to PDF operation
  async executeExcelToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Excel spreadsheet', 'error');
      return;
    }
        
    const sheetName = document.getElementById('excel-sheet-name').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'excel_to_pdf');
    if (sheetName) {
      formData.append('sheet_name', sheetName);
    }
        
    await this.processFiles(formData, 'Converting Excel to PDF...');
  },
    
  // Execute HTML to PDF operation
  async executeHtmlToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one HTML file', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'html_to_pdf');
        
    await this.processFiles(formData, 'Converting HTML to PDF...');
  },
    
  // Execute PDF to PowerPoint operation
  async executePdfToPowerpoint() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one PDF file', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'pdf_to_powerpoint');
        
    await this.processFiles(formData, 'Converting PDF to PowerPoint...');
  },
    
  // Execute IPYNB to PDF operation
  async executeIpynbToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Jupyter Notebook', 'error');
      return;
    }
        
    const cleanup = document.getElementById('ipynb-to-pdf-cleanup').checked;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'ipynb_to_pdf');
    formData.append('cleanup', cleanup);
        
    await this.processFiles(formData, 'Converting Jupyter Notebook to PDF...');
  },
    
  // Execute IPYNB to DOCX operation
  async executeIpynbToDocx() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Jupyter Notebook', 'error');
      return;
    }
        
    const cleanup = document.getElementById('ipynb-to-docx-cleanup').checked;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'ipynb_to_docx');
    formData.append('cleanup', cleanup);
        
    await this.processFiles(formData, 'Converting Jupyter Notebook to DOCX...');
  },
    
  // Execute PY to IPYNB operation
  async executePyToIpynb() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Python file', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'py_to_ipynb');
        
    await this.processFiles(formData, 'Converting Python to Jupyter Notebook...');
  },
    
  // Execute PY to PDF operation
  async executePyToPdf() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Python file', 'error');
      return;
    }
        
    const cleanup = document.getElementById('py-to-pdf-cleanup').checked;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'py_to_pdf');
    formData.append('cleanup', cleanup);
        
    await this.processFiles(formData, 'Converting Python to PDF...');
  },
    
  // Execute IPYNB to PY operation
  async executeIpynbToPy() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Jupyter Notebook', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'ipynb_to_py');
        
    await this.processFiles(formData, 'Extracting Python code from Jupyter Notebook...');
  },
    
  // Execute PY to DOCX operation
  async executePyToDocx() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one Python file', 'error');
      return;
    }
        
    const cleanup = document.getElementById('py-to-docx-cleanup').checked;
    const style = document.getElementById('py-to-docx-style').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'py_to_docx');
    formData.append('cleanup', cleanup);
    formData.append('style', style);
        
    await this.processFiles(formData, 'Converting Python to DOCX...');
  },
    
  // Execute workflow operation
  async executeWorkflow() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one file for workflow processing', 'error');
      return;
    }
        
    const operations = document.getElementById('workflow-operations').value;
        
    if (!operations) {
      App.showToast('Please enter workflow operations', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(operations);
    } catch (e) {
      App.showToast('Invalid JSON in workflow operations', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'process_workflow');
    formData.append('operations', operations);
        
    await this.processFiles(formData, 'Processing workflow...');
  },
    
  // Execute bulk operation
  async executeBulk() {
    if (this.files.size < 1) {
      App.showToast('Please select at least one file for bulk processing', 'error');
      return;
    }
        
    const operation = document.getElementById('bulk-operation').value;
        
    if (!operation) {
      App.showToast('Please select a bulk operation', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'bulk_process');
    formData.append('bulk_operation', operation);
        
    await this.processFiles(formData, 'Processing bulk operation...');
  },
    
  // Execute compress image operation
  async executeCompressImage() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one image file', 'error');
      return;
    }
        
    const quality = document.getElementById('compress-image-quality').value;
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'compress_image');
    if (quality) {
      formData.append('quality', quality);
    }
        
    await this.processFiles(formData, 'Compressing image...');
  },
    
  // Execute resize image operation
  async executeResizeImage() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one image file', 'error');
      return;
    }
        
    const width = document.getElementById('resize-image-width').value;
    const height = document.getElementById('resize-image-height').value;
        
    if (!width || !height) {
      App.showToast('Please enter both width and height', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'resize_image');
    formData.append('width', width);
    formData.append('height', height);
        
    await this.processFiles(formData, 'Resizing image...');
  },
    
  // Execute crop image operation
  async executeCropImage() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one image file', 'error');
      return;
    }
        
    const box = document.getElementById('crop-image-box').value;
        
    if (!box) {
      App.showToast('Please enter crop box coordinates', 'error');
      return;
    }
        
    // Validate JSON
    try {
      JSON.parse(box);
    } catch (e) {
      App.showToast('Invalid JSON in crop box coordinates', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'crop_image');
    formData.append('box', box);
        
    await this.processFiles(formData, 'Cropping image...');
  },
    
  // Execute convert image operation
  async executeConvertImage() {
    if (this.files.size !== 1) {
      App.showToast('Please select exactly one image file', 'error');
      return;
    }
        
    const outputFormat = document.getElementById('convert-image-format').value;
        
    if (!outputFormat) {
      App.showToast('Please select an output format', 'error');
      return;
    }
        
    const formData = new FormData();
    this.files.forEach((file) => {
      formData.append('file', file);
    });
    formData.append('operation', 'convert_image_format');
    formData.append('output_format', outputFormat);
        
    await this.processFiles(formData, 'Converting image format...');
  },
    
  // Process files with the backend with improved error handling and progress tracking
  async processFiles(formData, loadingMessage) {
    try {
      console.log(`\n=== processFiles() called ===`);
      console.log(`Loading message: ${loadingMessage}`);
      
      // Validate that we have files
      let fileCount = 0;
      let hasFile = false;
      let hasDatabaseFileId = false;
      let fileKeys = [];
      
      console.log(`📋 Inspecting FormData entries:`);
      
      for (let [key, value] of formData.entries()) {
        if (value instanceof File) {
          console.log(`  ✓ ${key}: File(${value.name}, ${value.size} bytes, type: ${value.type || 'auto-detect'})`);
          if (key === 'file' || key === 'files') {
            hasFile = true;
            fileCount++;
            fileKeys.push(key);
          }
        } else {
          console.log(`  - ${key}: ${value}`);
          // Check for database file IDs
          if (key === 'file_id' || key === 'file_ids') {
            hasDatabaseFileId = true;
          }
        }
      }
      
      console.log(`\n📊 FormData Summary:`);
      console.log(`  Total file entries: ${fileCount}`);
      console.log(`  Has 'file' or 'files' key: ${hasFile}`);
      console.log(`  Has 'file_id' or 'file_ids': ${hasDatabaseFileId}`);
      console.log(`  File keys found: ${fileKeys.length > 0 ? fileKeys.join(', ') : 'none'}`);
      
      // Accept either actual files OR database file IDs
      if ((!hasFile && !hasDatabaseFileId) || (fileCount === 0 && !hasDatabaseFileId)) {
        console.error(`❌ NO FILE FOUND IN FORMDATA - ABORTING REQUEST`);
        App.showToast('⚠️ No file found. Please select a PDF file before processing.', 'error');
        this.displayError('No file selected for upload', 'File Error');
        return;
      }
      
      console.log(`✓ File validation passed, proceeding with upload...`);
      
      // Show loading state
      this.showProcessingState(loadingMessage);
            
      // Log request details for debugging
      console.log(`\n📡 Sending POST request to /api/process-pdf`);
      if (hasDatabaseFileId) {
        console.log(`   Body: FormData with database file ID(s) and operation data`);
      } else {
        console.log(`   Body: FormData with ${fileCount} file(s) and operation data`);
      }
            
      const response = await fetch('/api/process-pdf', {
        method: 'POST',
        body: formData,
        credentials: 'include'  // Ensure session cookies are sent
        // Do NOT set Content-Type header - let browser set it with proper boundary
      });
            
      console.log(`📨 Response received: ${response.status} ${response.statusText}`);
      
      // Check content-type to ensure we're getting JSON, not HTML error pages
      const contentType = response.headers.get('content-type');
      const isJson = contentType && contentType.includes('application/json');
      
      console.log(`📋 Content-Type: ${contentType || 'not specified'}, Is JSON: ${isJson}`);
      
      // Helper function to safely parse JSON response
      const parseJsonResponse = async (resp) => {
        try {
          if (isJson) {
            return await resp.json();
          } else {
            return { error: 'Server returned non-JSON response' };
          }
        } catch (e) {
          console.warn('Failed to parse error response as JSON:', e);
          return { error: 'Failed to parse server response' };
        }
      };
            
      // Handle authentication errors (401 Unauthorized) - MUST be checked BEFORE other errors
      if (response.status === 401) {
        console.error('❌ Authentication required - User not logged in');
        App.showToast('Your session has expired. Please log in again to continue.', 'error');
        this.displayError(
          'You must be logged in to use PDF tools.\nPlease log in or create an account.',
          'Authentication Required'
        );
        
        // Redirect to login after a delay
        setTimeout(() => {
          window.location.href = '/login';
        }, 2000);
        return;
      }
            
      // Handle different response statuses
      if (response.status === 400) {
        const errorData = await parseJsonResponse(response);
        const errorMsg = errorData.error || 'Invalid request data';
        console.error(`❌ Bad Request (400): ${errorMsg}`);
        App.showToast(`Error: ${errorMsg}`, 'error');
        this.displayError(errorMsg, 'File Processing');
        return;
      }
            
      if (response.status === 401) {
        console.error('❌ Authentication required');
        App.showToast('Authentication required. Please log in again.', 'error');
        this.displayError('Authentication required. Please log in again.', 'Authentication');
        setTimeout(() => {
          window.location.href = '/login';
        }, 1500);
        return;
      }
            
      if (response.status === 403) {
        console.error('❌ Access forbidden');
        App.showToast('Access forbidden. You do not have permission to perform this action.', 'error');
        this.displayError('Access forbidden. You do not have permission to perform this action.', 'Authorization');
        return;
      }
            
      if (response.status === 500) {
        console.error('❌ Server error (500)');
        const errorData = await parseJsonResponse(response);
        const errorMsg = errorData.error || 'Server error occurred. Please try again later.';
        App.showToast(errorMsg, 'error');
        this.displayError(errorMsg, 'Server Error');
        return;
      }
            
      if (!response.ok) {
        const errorData = await parseJsonResponse(response);
        const errorMsg = errorData.error || `Server error (${response.status})`;
        console.error(`❌ Server error: ${errorMsg}`);
        App.showToast(errorMsg, 'error');
        this.displayError(errorMsg, 'Server Error');
        return;
      }
      
      // Verify response is JSON before attempting to parse
      if (!isJson) {
        console.error(`❌ Expected JSON response but got: ${contentType}`);
        try {
          const responseText = await response.clone().text();
          const firstChars = responseText.substring(0, 200);
          console.error(`Response body starts with: ${firstChars}`);
          
          // Check if response is an HTML login page (common redirect response)
          if (firstChars.includes('<!DOCTYPE') || firstChars.includes('<html') || firstChars.includes('Login')) {
            console.error('❌ Received HTML login page - user may not be authenticated');
            App.showToast('Please log in to access this feature.', 'error');
            this.displayError(
              'You must be logged in to use PDF tools.\nRedirecting to login page...',
              'Login Required'
            );
            setTimeout(() => {
              window.location.href = '/login';
            }, 2000);
            return;
          }
        } catch (e) {
          console.warn('Could not read response text');
        }
        App.showToast('Server returned invalid response format. Please try again.', 'error');
        this.displayError('Server returned invalid response format', 'Response Format Error');
        return;
      }
      
      let data;
      try {
        data = await response.json();
      } catch (e) {
        console.error('❌ Failed to parse JSON response:', e);
        App.showToast('Server returned invalid JSON. Please try again.', 'error');
        this.displayError('Invalid server response format', 'Response Format Error');
        return;
      }
      console.log(`✓ Response data:`, data);
            
      if (data.success) {
        console.log(`✓ Operation successful!`);
        
        // If we have a task ID, start polling for progress
        if (data.task_id) {
          await this.trackTaskProgress(data.task_id);
        } else {
          App.showToast('✓ Operation completed successfully!', 'success');
          
          // Handle download - this is the key part!
          if (data.download_url) {
            console.log(`📥 Download URL provided: ${data.download_url}`);
            // Wait a moment for the response to complete, then download
            setTimeout(() => {
              console.log(`Starting automatic download...`);
              this.downloadWithRetry(data.download_url);
            }, 500);
          } else if (data.file_id) {
            const download_url = `/pdf/download/${data.file_id}`;
            console.log(`📥 File ID provided, constructing URL: ${download_url}`);
            setTimeout(() => {
              console.log(`Starting automatic download...`);
              this.downloadWithRetry(download_url);
            }, 500);
          } else {
            console.log(`⚠️ No download URL provided in response`);
            console.log(`Response data:`, data);
          }
                  
          // Close modal and reset tool form after short delay
          setTimeout(() => {
            // Reset the current tool's form
            if (App.state && App.state.currentTool) {
              this.resetToolForm(App.state.currentTool);
            }
            // Clear files after successful operation
            console.log(`✓ Operation complete - clearing files from memory`);
            this.files.clear();
            App.closeModal();
          }, 2000);
        }
        
        // NOTE: Files are cleared when modal closes (see main.js closeModal function)
        console.log(`ℹ️ Files will be cleared when modal closes or new tool is opened`);
        
      } else {
        console.error(`❌ Operation failed: ${data.error}`);
        App.showToast(data.error || 'Operation failed', 'error');
        this.displayError(data.error || 'Operation failed', 'File Processing');
      }
    } catch (error) {
      console.error('❌ Processing error:', error);
      App.showToast(`Network error: ${error.message || 'Failed to connect to server'}`, 'error');
      this.displayError(error.message || 'Failed to connect to server', 'Network Error');
    } finally {
      this.hideProcessingState();
    }
  },
  
  // Track task progress
  async trackTaskProgress(taskId) {
    const maxRetries = 60; // 5 minutes with 5 second intervals
    let retries = 0;
    const startTime = Date.now();
    
    const progressContainer = document.createElement('div');
    progressContainer.className = 'progress-container';
    
    // Insert progress container after the execute button
    const executeButton = document.querySelector('[id$="-execute"]');
    if (executeButton && executeButton.parentNode) {
      executeButton.parentNode.insertBefore(progressContainer, executeButton.nextSibling);
    }
    
    // Initialize completion percentage display
    const completionElements = this.initCompletionPercentageDisplay(progressContainer);
    
    const progressBar = completionElements.bar;
    const progressText = completionElements.message;
    
    try {
      while (retries < maxRetries) {
        const response = await fetch(`/api/task-status/${taskId}`);
        
        // Check response status
        if (!response.ok) {
          console.error(`❌ Task status fetch failed: ${response.status}`);
          progressContainer.remove();
          App.showToast(`Failed to check task status (${response.status})`, 'error');
          return;
        }
        
        // Check content-type
        const contentType = response.headers.get('content-type');
        const isJson = contentType && contentType.includes('application/json');
        
        if (!isJson) {
          console.error(`❌ Expected JSON but got: ${contentType}`);
          progressContainer.remove();
          App.showToast('Server returned invalid response format', 'error');
          return;
        }
        
        let statusData;
        try {
          statusData = await response.json();
        } catch (e) {
          console.error('Failed to parse task status response:', e);
          progressContainer.remove();
          App.showToast('Failed to parse server response', 'error');
          return;
        }
        
        if (statusData.status === 'SUCCESS') {
          // Task completed successfully - update to 100%
          this.updateCompletionPercentage(100, completionElements);
          this.updateCompletionMessage('✓ Completed!', completionElements, 'complete');
          
          setTimeout(() => {
            progressContainer.remove();
            App.showToast('Operation completed successfully!', 'success');
            
            // Display result information
            this.displayResult(statusData.result, statusData.operation);
            
            // Close modal after short delay
            setTimeout(() => {
              App.closeModal();
            }, 2000);
          }, 500);
          return;
        } else if (statusData.status === 'FAILURE') {
          // Task failed
          progressContainer.remove();
          App.showToast(`Operation failed: ${statusData.error || 'Unknown error'}`, 'error');
          // Display detailed error information
          this.displayError(statusData.error, statusData.operation);
          return;
        } else if (statusData.status === 'PROGRESS') {
          // Task in progress - update with animated percentage
          const progress = statusData.progress || 0;
          const message = statusData.message || 'Processing...';
          
          // Update completion percentage with animation
          this.updateCompletionPercentage(progress, completionElements);
          this.updateCompletionMessage(message, completionElements, 'processing');
          
          // Update time estimate if progress > 0
          if (progress > 0) {
            this.updateTimeEstimate(startTime, progress, completionElements);
          }
        } else if (statusData.status === 'PENDING') {
          // Task is waiting
          this.updateCompletionMessage('Waiting to start...', completionElements, 'pending');
        }
        
        // Wait 5 seconds before checking again
        await new Promise(resolve => setTimeout(resolve, 5000));
        retries++;
      }
      
      // Max retries exceeded
      progressContainer.remove();
      App.showToast('Operation timed out. Please check back later.', 'warning');
    } catch (error) {
      console.error('Progress tracking error:', error);
      progressContainer.remove();
      App.showToast(`Progress tracking failed: ${error.message}`, 'error');
      // Display detailed error information
      this.displayError(error.message, 'Progress Tracking');
    }
  },

  // ===== COMPLETION PERCENTAGE TRACKING =====
  
  // Initialize completion percentage display
  initCompletionPercentageDisplay(container) {
    const completionHTML = `
      <div class="completion-progress">
        <div class="progress-circular" id="completion-circle">
          <div class="progress-circular__text">
            <div class="progress-circular__percent" id="completion-percent">0%</div>
          </div>
        </div>
        <div class="progress-info" id="completion-info">
          <div class="progress-info__message" id="completion-message">Starting process...</div>
          <div class="progress-bar-container">
            <div class="progress-bar" id="completion-bar" style="width: 0%"></div>
          </div>
          <div class="progress-info__details">
            <div class="progress-info__item">
              <div class="progress-info__item-icon">
                <i class="ri-time-line"></i>
              </div>
              <span id="completion-time">Estimated: Calculating...</span>
            </div>
            <div class="progress-info__item">
              <div class="progress-status">
                <div class="progress-status__indicator" id="completion-status-indicator"></div>
                <span class="progress-status__text" id="completion-status">Processing</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;
    
    container.innerHTML = completionHTML;
    return {
      circle: document.getElementById('completion-circle'),
      percent: document.getElementById('completion-percent'),
      bar: document.getElementById('completion-bar'),
      message: document.getElementById('completion-message'),
      timeEstimate: document.getElementById('completion-time'),
      statusIndicator: document.getElementById('completion-status-indicator'),
      statusText: document.getElementById('completion-status')
    };
  },

  // Update completion percentage with animation
  updateCompletionPercentage(percentage, elements) {
    if (!elements) return;
    
    // Clamp percentage between 0 and 100
    const clampedPercent = Math.min(100, Math.max(0, percentage));
    
    // Update circular progress using CSS variable
    if (elements.circle) {
      const angle = (clampedPercent / 100) * 360;
      elements.circle.style.setProperty('--progress-angle', `${angle}deg`);
    }
    
    // Update percentage text
    if (elements.percent) {
      elements.percent.textContent = `${Math.round(clampedPercent)}%`;
    }
    
    // Update progress bar
    if (elements.bar) {
      elements.bar.style.width = `${clampedPercent}%`;
    }
    
    // Update status indicator color
    if (elements.statusIndicator) {
      if (clampedPercent === 100) {
        elements.statusIndicator.classList.add('complete');
        if (elements.circle) {
          elements.circle.classList.add('complete');
        }
      } else {
        elements.statusIndicator.classList.remove('complete');
        if (elements.circle) {
          elements.circle.classList.remove('complete');
        }
      }
    }
  },

  // Update completion message
  updateCompletionMessage(message, elements, statusType = 'processing') {
    if (!elements || !elements.message) return;
    
    elements.message.textContent = message;
    
    if (elements.statusText) {
      elements.statusText.textContent = statusType.charAt(0).toUpperCase() + statusType.slice(1);
    }
  },

  // Update time estimate
  updateTimeEstimate(startTime, currentProgress, elements) {
    if (!elements || !elements.timeEstimate || currentProgress <= 0) return;
    
    const elapsedSeconds = (Date.now() - startTime) / 1000;
    const remainingSeconds = (elapsedSeconds / currentProgress) * (100 - currentProgress);
    
    let timeString = '';
    if (remainingSeconds < 60) {
      timeString = `${Math.round(remainingSeconds)}s remaining`;
    } else if (remainingSeconds < 3600) {
      timeString = `${Math.round(remainingSeconds / 60)}m remaining`;
    } else {
      timeString = `${Math.round(remainingSeconds / 3600)}h remaining`;
    }
    
    elements.timeEstimate.innerHTML = `
      <i class="ri-time-line"></i>
      ${timeString}
    `;
  },

  // Create stacked progress for multiple features
  createFeaturesProgress(features, container) {
    let html = '<div class="features-progress">';
    
    features.forEach((feature, index) => {
      html += `
        <div class="feature-progress-item" id="feature-${index}">
          <div class="feature-progress-item__name">${feature.name}</div>
          <div class="feature-progress-item__bar">
            <div class="feature-progress-item__bar-fill" id="feature-bar-${index}" style="width: 0%"></div>
          </div>
          <div class="feature-progress-item__percent" id="feature-percent-${index}">0%</div>
        </div>
      `;
    });
    
    html += '</div>';
    container.innerHTML = html;
    
    return features.reduce((acc, feature, index) => {
      acc[`feature_${index}`] = {
        bar: document.getElementById(`feature-bar-${index}`),
        percent: document.getElementById(`feature-percent-${index}`)
      };
      return acc;
    }, {});
  },

  // Update individual feature progress
  updateFeatureProgress(featureIndex, percentage, featuresElements) {
    if (!featuresElements || !featuresElements[`feature_${featureIndex}`]) return;
    
    const clampedPercent = Math.min(100, Math.max(0, percentage));
    const feature = featuresElements[`feature_${featureIndex}`];
    
    if (feature.bar) {
      feature.bar.style.width = `${clampedPercent}%`;
    }
    
    if (feature.percent) {
      feature.percent.textContent = `${Math.round(clampedPercent)}%`;
    }
  },

  // Create dashboard completion overview
  createDashboardCompletion(stats, container) {
    let html = '<div class="dashboard-completion">';
    
    const completionCards = [
      { title: 'Total Features', value: stats.totalFeatures || 0, icon: 'ri-layout-grid-line' },
      { title: 'Completed', value: stats.completedFeatures || 0, icon: 'ri-checkbox-circle-line' },
      { title: 'In Progress', value: stats.inProgressFeatures || 0, icon: 'ri-loader-4-line' },
      { title: 'Overall Progress', value: stats.overallProgress || 0, unit: '%', icon: 'ri-pulse-line' }
    ];
    
    completionCards.forEach(card => {
      html += `
        <div class="completion-card">
          <div class="completion-card__icon">
            <i class="${card.icon}"></i>
          </div>
          <div class="completion-card__title">${card.title}</div>
          <div class="completion-card__value">${card.value}</div>
          ${card.unit ? `<div class="completion-card__unit">${card.unit}</div>` : ''}
        </div>
      `;
    });
    
    html += '</div>';
    container.innerHTML = html;
  },
  
  // Display result information
  displayResult(result, operation) {
    if (!result) return;
    
    const resultContainer = document.createElement('div');
    resultContainer.className = 'result-container';
    
    let resultHTML = `
      <div class="result-header">
        <h3>Operation Completed</h3>
        <p class="result-operation">${operation || 'PDF Processing'}</p>
      </div>
    `;
    
    if (result.filename) {
      resultHTML += `
        <div class="result-details">
          <div class="result-item">
            <span class="result-label">File:</span>
            <span class="result-value">${result.filename}</span>
          </div>
      `;
      
      if (result.size) {
        const sizeInKB = Math.round(result.size / 1024);
        resultHTML += `
          <div class="result-item">
            <span class="result-label">Size:</span>
            <span class="result-value">${sizeInKB} KB</span>
          </div>
        `;
      }
      
      resultHTML += `
        </div>
        <div class="result-actions">
          <button class="btn btn--primary" onclick="PDFTools.downloadResult('${result.filename}')">
            <i class="ri-download-line"></i>
            Download
          </button>
        </div>
      `;
    }
    
    if (result.message) {
      resultHTML += `
        <div class="result-message">
          <p>${result.message}</p>
        </div>
      `;
    }
    
    resultHTML += `
      <div class="result-timestamp">
        <small>Completed at ${new Date().toLocaleTimeString()}</small>
      </div>
    `;
    
    resultContainer.innerHTML = resultHTML;
    
    // Insert result container after the execute button
    const executeButton = document.querySelector('[id$="-execute"]');
    if (executeButton && executeButton.parentNode) {
      executeButton.parentNode.insertBefore(resultContainer, executeButton.nextSibling);
    }
    
    // Auto-hide result after 10 seconds
    setTimeout(() => {
      if (resultContainer.parentNode) {
        resultContainer.remove();
      }
    }, 10000);
  },
  
  // Download result file
  downloadResult(filename) {
    if (filename) {
      // Create download link
      const downloadUrl = `/download/${filename}`;
      window.location.href = downloadUrl;
    }
  },
  
  // Display error information
  displayError(error, operation) {
    if (!error) return;
    
    const errorContainer = document.createElement('div');
    errorContainer.className = 'error-container';
    
    errorContainer.innerHTML = `
      <div class="error-header">
        <h3><i class="ri-error-warning-line"></i> Operation Failed</h3>
        <p class="error-operation">${operation || 'PDF Processing'}</p>
      </div>
      <div class="error-details">
        <div class="error-message">
          <p><strong>Error:</strong> ${error}</p>
        </div>
        <div class="error-timestamp">
          <small>Occurred at ${new Date().toLocaleTimeString()}</small>
        </div>
      </div>
      <div class="error-actions">
        <button class="btn btn--outline" onclick="this.parentElement.parentElement.remove()">
          <i class="ri-close-line"></i>
          Dismiss
        </button>
      </div>
    `;
    
    // Insert error container after the execute button
    const executeButton = document.querySelector('[id$="-execute"]');
    if (executeButton && executeButton.parentNode) {
      executeButton.parentNode.insertBefore(errorContainer, executeButton.nextSibling);
    }
    
    // Auto-hide error after 15 seconds
    setTimeout(() => {
      if (errorContainer.parentNode) {
        errorContainer.remove();
      }
    }, 15000);
  },
    
  // Show processing state with completion percentage
  showProcessingState(message) {
    const executeButtons = document.querySelectorAll('[id$="-execute"]');
    executeButtons.forEach(button => {
      button.disabled = true;
      button.innerHTML = `
        <div class="spinner progress-spinner"></div>
        ${message}
      `;
    });
    
    // Optionally add a mini progress bar to the button area
    executeButtons.forEach(button => {
      const miniProgressBar = document.createElement('div');
      miniProgressBar.className = 'mini-progress-bar';
      miniProgressBar.innerHTML = '<div class="mini-progress-bar__fill" style="width: 0%"></div>';
      if (button.parentNode) {
        button.parentNode.insertBefore(miniProgressBar, button);
      }
    });
  },
    
  // Hide processing state
  hideProcessingState() {
    const executeButtons = document.querySelectorAll('[id$="-execute"]');
    
    // Remove mini progress bars
    document.querySelectorAll('.mini-progress-bar').forEach(bar => bar.remove());
    
    executeButtons.forEach(button => {
      button.disabled = false;
            
      // Restore original button content based on tool
      const toolName = button.id.replace('-execute', '');
      const buttonContent = {
        merge: '<i class="ri-file-copy-line"></i> Merge PDFs',
        split: '<i class="ri-scissors-line"></i> Split PDF',
        compress: '<i class="ri-compasses-2-line"></i> Compress PDF',
        extract: '<i class="ri-text"></i> Extract Text',
        rotate: '<i class="ri-refresh-line"></i> Rotate PDF',
        convert: '<i class="ri-file-transfer-line"></i> Convert PDF',
        watermark: '<i class="ri-water-flash-line"></i> Add Watermark',
        protect: '<i class="ri-lock-line"></i> Protect PDF',
        unlock: '<i class="ri-lock-unlock-line"></i> Unlock PDF',
        sign: '<i class="ri-edit-line"></i> Sign PDF',
        'add-text': '<i class="ri-font-size"></i> Add Text',
        'fill-forms': '<i class="ri-edit-box-line"></i> Fill Forms',
        annotate: '<i class="ri-edit-line"></i> Annotate PDF',
        redact: '<i class="ri-edit-line"></i> Redact PDF',
        'page-numbers': '<i class="ri-list-ordered"></i> Add Page Numbers',
        compare: '<i class="ri-file-copy-line"></i> Compare PDFs',
        repair: '<i class="ri-tools-line"></i> Repair PDF',
        organize: '<i class="ri-stack-line"></i> Organize Pages',
        'extract-pages': '<i class="ri-file-copy-line"></i> Extract Pages',
        'remove-pages': '<i class="ri-delete-bin-line"></i> Remove Pages',
        'word-to-pdf': '<i class="ri-file-word-line"></i> Word to PDF',
        'powerpoint-to-pdf': '<i class="ri-file-ppt-line"></i> PPT to PDF',
        'excel-to-pdf': '<i class="ri-file-excel-line"></i> Excel to PDF',
        'html-to-pdf': '<i class="ri-html5-line"></i> HTML to PDF',
        'pdf-to-powerpoint': '<i class="ri-file-ppt-line"></i> PDF to PPT',
        'ipynb-to-pdf': '<i class="ri-file-code-line"></i> IPYNB to PDF',
        'ipynb-to-docx': '<i class="ri-file-word-line"></i> IPYNB to DOCX',
        'py-to-ipynb': '<i class="ri-file-code-line"></i> PY to IPYNB',
        'py-to-pdf': '<i class="ri-file-code-line"></i> PY to PDF',
        'ipynb-to-py': '<i class="ri-file-code-line"></i> IPYNB to PY',
        'py-to-docx': '<i class="ri-file-word-line"></i> PY to DOCX',
        workflow: '<i class="ri-settings-4-line"></i> Process Workflow',
        bulk: '<i class="ri-stack-line"></i> Bulk Process',
        'compress-image': '<i class="ri-image-line"></i> Compress Image',
        'resize-image': '<i class="ri-fullscreen-line"></i> Resize Image',
        'crop-image': '<i class="ri-crop-line"></i> Crop Image',
        'convert-image': '<i class="ri-exchange-line"></i> Convert Image'
      };
            
      button.innerHTML = buttonContent[toolName] || 'Execute';
    });
  },

  /**
   * Download a file from a URL
   * Automatically triggers browser download
   */
  downloadFile(url, filename = null) {
    console.log(`📥 Starting download from: ${url}`);
    
    try {
      // Create a temporary anchor element
      const link = document.createElement('a');
      link.href = url;
      
      // Extract filename from URL if not provided
      if (filename) {
        link.download = filename;
      } else if (url.includes('/pdf/download/')) {
        // Extract filename from URL
        const urlParts = url.split('/');
        link.download = decodeURIComponent(urlParts[urlParts.length - 1]);
      } else {
        link.download = 'downloaded-file.pdf';
      }
      
      console.log(`📥 Downloading as: ${link.download}`);
      
      // Append to body (required for Firefox)
      document.body.appendChild(link);
      
      // Trigger the download
      link.click();
      
      // Remove the link element
      document.body.removeChild(link);
      
      console.log(`✓ Download initiated successfully`);
      return true;
    } catch (error) {
      console.error(`❌ Download failed: ${error.message}`);
      App.showToast(`Download failed: ${error.message}`, 'error');
      return false;
    }
  },

  /**
   * Enhanced download handler with retry logic
   */
  downloadWithRetry(url, filename = null, maxRetries = 3) {
    console.log(`📥 Download with retry: ${url} (attempt 1/${maxRetries})`);
    
    let attempt = 1;
    const tryDownload = () => {
      if (this.downloadFile(url, filename)) {
        console.log(`✓ Download successful`);
        return true;
      }
      
      if (attempt < maxRetries) {
        attempt++;
        console.log(`⚠️ Retry attempt ${attempt}/${maxRetries}...`);
        setTimeout(tryDownload, 500);
      } else {
        console.error(`❌ Download failed after ${maxRetries} attempts`);
        App.showToast(`Download failed after ${maxRetries} attempts`, 'error');
      }
    };
    
    tryDownload();
  }
};

// Make PDFTools available globally
window.PDFTools = PDFTools;