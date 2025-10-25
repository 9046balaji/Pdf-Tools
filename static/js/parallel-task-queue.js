/**
 * Parallel Task Queue Manager
 * Allows multiple PDF operations to run simultaneously
 * Each task is independent and runs in parallel
 */

class ParallelTaskQueueManager {
  constructor() {
    this.taskQueue = new Map(); // All tasks (running, queued, completed)
    this.runningTasks = new Set(); // Currently running tasks
    this.completedTasks = new Set(); // Finished tasks
    this.failedTasks = new Set(); // Failed tasks
    this.maxConcurrentTasks = 5; // Allow up to 5 tasks at same time
    
    this.notificationSettings = {
      autoNotify: true,
      soundEnabled: true,
      desktopNotificationEnabled: true,
      showQueueUpdates: true
    };
    
    // Load saved tasks from localStorage
    this.loadTasksFromStorage();
    
    // Request notification permission
    this.requestNotificationPermission();
  }

  /**
   * Get current queue statistics
   */
  getQueueStats() {
    return {
      total: this.taskQueue.size,
      running: this.runningTasks.size,
      completed: this.completedTasks.size,
      failed: this.failedTasks.size,
      queued: this.taskQueue.size - this.runningTasks.size - this.completedTasks.size - this.failedTasks.size,
      maxConcurrent: this.maxConcurrentTasks
    };
  }

  /**
   * Submit a PDF operation task (will run in parallel)
   */
  async submitTask(operationType, file, params = {}) {
    const taskId = `${operationType}-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
    
    // Determine which API endpoint and method to use
    let apiEndpoint, formData;
    
    switch(operationType) {
      case 'convert':
        apiEndpoint = '/api/async-convert';
        formData = new FormData();
        formData.append('file', file);
        formData.append('output_format', params.format || 'pdf_a');
        break;
        
      case 'compress':
        apiEndpoint = '/api/async-compress';
        formData = new FormData();
        formData.append('file', file);
        formData.append('compression_level', params.level || 'balanced');
        break;
        
      case 'rotate':
        apiEndpoint = '/api/async-rotate';
        formData = new FormData();
        formData.append('file', file);
        formData.append('rotation_angle', params.angle || 90);
        break;

      case 'split':
        apiEndpoint = '/api/async-split';
        formData = new FormData();
        formData.append('file', file);
        break;

      case 'extract':
        apiEndpoint = '/api/async-extract-text';
        formData = new FormData();
        formData.append('file', file);
        break;

      case 'watermark':
        apiEndpoint = '/api/async-watermark';
        formData = new FormData();
        formData.append('file', file);
        formData.append('watermark_text', params.text || 'Watermark');
        formData.append('opacity', params.opacity || 0.3);
        formData.append('font_size', params.fontSize || 60);
        break;

      case 'protect':
        apiEndpoint = '/api/async-protect';
        formData = new FormData();
        formData.append('file', file);
        formData.append('owner_password', params.ownerPassword || '');
        formData.append('user_password', params.userPassword || '');
        break;

      case 'unlock':
        apiEndpoint = '/api/async-unlock';
        formData = new FormData();
        formData.append('file', file);
        formData.append('password', params.password || '');
        break;

      case 'add-text':
        apiEndpoint = '/api/async-add-text';
        formData = new FormData();
        formData.append('file', file);
        formData.append('text', params.text || '');
        formData.append('x', params.x || 100);
        formData.append('y', params.y || 100);
        formData.append('font_size', params.fontSize || 12);
        break;

      case 'repair':
        apiEndpoint = '/api/async-repair';
        formData = new FormData();
        formData.append('file', file);
        break;

      case 'compare':
        apiEndpoint = '/api/async-compare';
        formData = new FormData();
        if (Array.isArray(file) && file.length >= 2) {
          formData.append('file1', file[0]);
          formData.append('file2', file[1]);
        } else {
          throw new Error('Compare requires two files');
        }
        break;

      case 'extract-pages':
        apiEndpoint = '/api/async-extract-pages';
        formData = new FormData();
        formData.append('file', file);
        formData.append('pages', params.pages || '1');
        break;
        
      case 'merge':
        apiEndpoint = '/api/async-merge';
        formData = new FormData();
        if (Array.isArray(file)) {
          file.forEach(f => formData.append('files', f));
        } else {
          formData.append('files', file);
        }
        break;
        
      default:
        throw new Error(`Unknown operation type: ${operationType}`);
    }

    // Create task info
    const taskInfo = {
      taskId: taskId,
      operation: operationType,
      filename: Array.isArray(file) ? `${file.length} files` : file.name,
      params: params,
      status: 'QUEUED',
      progress: 0,
      message: 'Waiting in queue...',
      startTime: new Date(),
      queuePosition: this.taskQueue.size + 1,
      apiEndpoint: apiEndpoint,
      formData: formData
    };

    // Add to queue
    this.taskQueue.set(taskId, taskInfo);
    this.saveTasksToStorage();

    console.log(`Task ${taskId} queued (position ${taskInfo.queuePosition})`);
    
    // Show queue notification
    App.showToast(
      `📋 ${operationType.toUpperCase()} queued! Running: ${this.runningTasks.size}, Queued: ${this.getQueueStats().queued}`,
      'info'
    );

    // Try to start this task immediately if slots available
    this.processQueue();

    return taskId;
  }

  /**
   * Process the queue - start tasks if we have available slots
   */
  async processQueue() {
    const stats = this.getQueueStats();
    const availableSlots = this.maxConcurrentTasks - stats.running;

    if (availableSlots <= 0) {
      console.log(`Queue full (${stats.running}/${this.maxConcurrentTasks} running)`);
      return;
    }

    // Find queued tasks and start them
    let started = 0;
    for (const [taskId, taskInfo] of this.taskQueue.entries()) {
      if (started >= availableSlots) break;
      
      if (taskInfo.status === 'QUEUED') {
        this.startTask(taskId);
        started++;
      }
    }
  }

  /**
   * Start a specific task
   */
  async startTask(taskId) {
    const taskInfo = this.taskQueue.get(taskId);
    if (!taskInfo) {
      console.error(`Task ${taskId} not found`);
      return;
    }

    if (taskInfo.status !== 'QUEUED') {
      console.warn(`Task ${taskId} is not queued (status: ${taskInfo.status})`);
      return;
    }

    // Move to running
    taskInfo.status = 'PROGRESS';
    taskInfo.message = 'Starting...';
    taskInfo.progress = 5;
    taskInfo.actualStartTime = new Date();
    this.runningTasks.add(taskId);

    console.log(`Starting task ${taskId} (${this.runningTasks.size}/${this.maxConcurrentTasks} running)`);

    try {
      // Submit to backend
      const response = await fetch(taskInfo.apiEndpoint, {
        method: 'POST',
        body: taskInfo.formData,
        headers: {
          'X-Requested-With': 'XMLHttpRequest'
        },
        credentials: 'include'
      });

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(errorData.error || `HTTP ${response.status}`);
      }

      const data = await response.json();
      const celeryTaskId = data.task_id;

      // Store Celery task ID for polling
      taskInfo.celeryTaskId = celeryTaskId;
      taskInfo.message = 'Processing...';

      // Start polling for this task
      this.startPollingTask(taskId);

      this.saveTasksToStorage();

      // Show notification
      App.showToast(
        `▶️ ${taskInfo.operation.toUpperCase()} started! (${this.runningTasks.size} running)`,
        'success'
      );

      // Update UI
      this.updateQueueUI();

    } catch (error) {
      console.error(`Error starting task ${taskId}:`, error);
      taskInfo.status = 'FAILURE';
      taskInfo.error = error.message;
      this.runningTasks.delete(taskId);
      this.failedTasks.add(taskId);
      this.saveTasksToStorage();
      
      App.showToast(`❌ Failed to start ${taskInfo.operation}: ${error.message}`, 'error');
      
      // Try to start next queued task
      this.processQueue();
    }
  }

  /**
   * Poll status of a running task
   */
  startPollingTask(taskId) {
    const taskInfo = this.taskQueue.get(taskId);
    if (!taskInfo || !taskInfo.celeryTaskId) return;

    // Poll every 2 seconds
    let pollCount = 0;
    const pollInterval = setInterval(async () => {
      try {
        const response = await fetch(`/api/task-status/${taskInfo.celeryTaskId}`, {
          method: 'GET',
          headers: { 'Accept': 'application/json' },
          credentials: 'include'
        });

        if (!response.ok) {
          throw new Error('Failed to get task status');
        }

        const data = await response.json();

        // Update task info
        taskInfo.status = data.status;
        taskInfo.progress = data.progress || 0;
        taskInfo.message = data.message || 'Processing...';

        if (data.status === 'SUCCESS') {
          // Task completed successfully
          clearInterval(pollInterval);
          taskInfo.result = data.result;
          taskInfo.completedTime = new Date();
          this.runningTasks.delete(taskId);
          this.completedTasks.add(taskId);
          
          console.log(`✅ Task ${taskId} completed`);
          this.handleTaskComplete(taskId, data);
          
          // Start next queued task
          this.processQueue();

        } else if (data.status === 'FAILURE') {
          // Task failed
          clearInterval(pollInterval);
          taskInfo.error = data.error;
          taskInfo.completedTime = new Date();
          this.runningTasks.delete(taskId);
          this.failedTasks.add(taskId);
          
          console.error(`❌ Task ${taskId} failed:`, data.error);
          this.handleTaskFailed(taskId, data);
          
          // Start next queued task
          this.processQueue();
        }

        this.saveTasksToStorage();
        this.updateQueueUI();

        pollCount++;
        // Slow down polling after 30 seconds
        if (pollCount > 15 && pollCount % 5 !== 0) {
          return;
        }

      } catch (error) {
        console.error(`Error polling task ${taskId}:`, error);
      }
    }, 2000);

    // Store interval ID for cleanup if needed
    if (!taskInfo.pollIntervals) {
      taskInfo.pollIntervals = [];
    }
    taskInfo.pollIntervals.push(pollInterval);
  }

  /**
   * Handle task completion
   */
  handleTaskComplete(taskId, data) {
    const taskInfo = this.taskQueue.get(taskId);
    if (!taskInfo) return;

    const duration = Math.round((taskInfo.completedTime - taskInfo.actualStartTime) / 1000);
    const message = `✅ ${taskInfo.operation.toUpperCase()} complete! (${duration}s)`;

    // Desktop notification
    this.showTaskNotification(message, 'success', data.result?.download_url);

    // Play success sound
    if (this.notificationSettings.soundEnabled) {
      this.playSound('success');
    }

    // Update UI
    this.updateQueueUI();
  }

  /**
   * Handle task failure
   */
  handleTaskFailed(taskId, data) {
    const taskInfo = this.taskQueue.get(taskId);
    if (!taskInfo) return;

    const message = `❌ ${taskInfo.operation.toUpperCase()} failed: ${data.error}`;

    // Desktop notification
    this.showTaskNotification(message, 'error');

    // Play error sound
    if (this.notificationSettings.soundEnabled) {
      this.playSound('error');
    }

    // Update UI
    this.updateQueueUI();
  }

  /**
   * Show notification
   */
  showTaskNotification(message, type = 'info', downloadUrl = null) {
    // Toast notification
    App.showToast(message, type);

    // Desktop notification
    if (this.notificationSettings.desktopNotificationEnabled && 'Notification' in window) {
      const title = type === 'success' ? '✅ Task Complete' : '❌ Task Failed';
      const options = {
        icon: type === 'success' ? '/static/icons/success.png' : '/static/icons/error.png',
        tag: `pdf-task-${Date.now()}`,
        requireInteraction: true
      };

      if (downloadUrl) {
        options.body = `${message}\nClick to download`;
      }

      const notification = new Notification(title, options);

      if (downloadUrl) {
        notification.onclick = () => {
          window.open(downloadUrl, '_blank');
          notification.close();
        };
      }
    }
  }

  /**
   * Update queue display UI
   */
  updateQueueUI() {
    const stats = this.getQueueStats();
    const panel = this.getOrCreateQueuePanel();

    if (stats.total === 0) {
      panel.style.display = 'none';
      return;
    }

    panel.style.display = 'block';

    // Update panel content
    const content = panel.querySelector('#parallel-queue-content');
    if (!content) return;

    let html = `
      <div class="queue-stats">
        <span class="queue-stat running">▶️ Running: <strong>${stats.running}</strong></span>
        <span class="queue-stat queued">📋 Queued: <strong>${stats.queued}</strong></span>
        <span class="queue-stat completed">✅ Done: <strong>${stats.completed}</strong></span>
        <span class="queue-stat failed">❌ Failed: <strong>${stats.failed}</strong></span>
      </div>
      <div class="queue-progress">
        <div class="queue-progress-bar" style="width: ${(stats.completed / stats.total) * 100}%"></div>
      </div>
    `;

    // List all tasks
    html += '<div class="queue-tasks">';
    for (const [taskId, taskInfo] of this.taskQueue.entries()) {
      const statusClass = taskInfo.status.toLowerCase();
      html += `
        <div class="queue-task-item ${statusClass}">
          <div class="queue-task-header">
            <span class="queue-task-operation">${taskInfo.operation.toUpperCase()}</span>
            <span class="queue-task-status">${this.getStatusIcon(taskInfo.status)} ${taskInfo.status}</span>
          </div>
          <div class="queue-task-file">${taskInfo.filename}</div>
      `;

      if (taskInfo.status === 'QUEUED') {
        html += `<div class="queue-task-message">Position: #${taskInfo.queuePosition}</div>`;
      } else if (taskInfo.status === 'PROGRESS') {
        html += `
          <div class="queue-task-progress">
            <div class="queue-task-progress-bar" style="width: ${taskInfo.progress}%"></div>
          </div>
          <div class="queue-task-message">${taskInfo.message} (${taskInfo.progress}%)</div>
        `;
      } else if (taskInfo.status === 'SUCCESS') {
        html += `
          <div class="queue-task-message">Completed in ${Math.round((taskInfo.completedTime - taskInfo.actualStartTime) / 1000)}s</div>
          ${taskInfo.result?.download_url ? `<a href="${taskInfo.result.download_url}" class="queue-task-download">📥 Download</a>` : ''}
        `;
      } else if (taskInfo.status === 'FAILURE') {
        html += `<div class="queue-task-error">${taskInfo.error}</div>`;
      }

      html += '</div>';
    }
    html += '</div>';

    content.innerHTML = html;
  }

  /**
   * Get status icon
   */
  getStatusIcon(status) {
    const icons = {
      'QUEUED': '⏳',
      'PROGRESS': '⏳',
      'SUCCESS': '✅',
      'FAILURE': '❌'
    };
    return icons[status] || '❓';
  }

  /**
   * Get or create queue panel
   */
  getOrCreateQueuePanel() {
    let panel = document.getElementById('parallel-queue-panel');
    
    if (!panel) {
      panel = document.createElement('div');
      panel.id = 'parallel-queue-panel';
      panel.className = 'parallel-queue-panel';
      
      const header = document.createElement('div');
      header.className = 'parallel-queue-header';
      header.innerHTML = `
        <h3 class="parallel-queue-title">🔄 Task Queue</h3>
        <button onclick="document.getElementById('parallel-queue-panel').style.display='none'" class="parallel-queue-close">✕</button>
      `;
      
      const content = document.createElement('div');
      content.id = 'parallel-queue-content';
      content.className = 'parallel-queue-content';
      
      panel.appendChild(header);
      panel.appendChild(content);
      document.body.appendChild(panel);
    }
    
    return panel;
  }

  /**
   * Play notification sound
   */
  playSound(type = 'success') {
    try {
      const audioContext = new (window.AudioContext || window.webkitAudioContext)();
      const oscillator = audioContext.createOscillator();
      const gainNode = audioContext.createGain();

      oscillator.connect(gainNode);
      gainNode.connect(audioContext.destination);

      if (type === 'success') {
        oscillator.frequency.value = 800;
        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.5);
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.5);
      } else if (type === 'error') {
        oscillator.frequency.value = 400;
        gainNode.gain.setValueAtTime(0.3, audioContext.currentTime);
        gainNode.gain.exponentialRampToValueAtTime(0.01, audioContext.currentTime + 0.8);
        oscillator.start(audioContext.currentTime);
        oscillator.stop(audioContext.currentTime + 0.8);
      }
    } catch (error) {
      console.warn('Could not play sound:', error);
    }
  }

  /**
   * Request notification permission
   */
  requestNotificationPermission() {
    if ('Notification' in window && Notification.permission === 'default') {
      Notification.requestPermission();
    }
  }

  /**
   * Get all tasks
   */
  getAllTasks() {
    return Array.from(this.taskQueue.values());
  }

  /**
   * Get task by ID
   */
  getTask(taskId) {
    return this.taskQueue.get(taskId);
  }

  /**
   * Save tasks to localStorage
   */
  saveTasksToStorage() {
    try {
      const tasks = Array.from(this.taskQueue.values()).map(task => ({
        ...task,
        formData: null, // Don't save FormData
        pollIntervals: null // Don't save intervals
      }));
      localStorage.setItem('parallel_task_queue', JSON.stringify(tasks));
    } catch (error) {
      console.warn('Failed to save tasks to localStorage:', error);
    }
  }

  /**
   * Load tasks from localStorage
   */
  loadTasksFromStorage() {
    try {
      const stored = localStorage.getItem('parallel_task_queue');
      if (stored) {
        const tasks = JSON.parse(stored);
        tasks.forEach(task => {
          // Only restore tasks from last 24 hours
          const startTime = new Date(task.startTime);
          const now = new Date();
          const hours = (now - startTime) / (1000 * 60 * 60);
          
          if (hours < 24 && task.status !== 'SUCCESS' && task.status !== 'FAILURE') {
            this.taskQueue.set(task.taskId, task);
          }
        });
      }
    } catch (error) {
      console.warn('Failed to load tasks from localStorage:', error);
    }
  }

  /**
   * Clear completed tasks
   */
  clearCompleted() {
    for (const [taskId, taskInfo] of this.taskQueue.entries()) {
      if (taskInfo.status === 'SUCCESS' || taskInfo.status === 'FAILURE') {
        this.taskQueue.delete(taskId);
      }
    }
    this.completedTasks.clear();
    this.failedTasks.clear();
    this.saveTasksToStorage();
    this.updateQueueUI();
  }

  /**
   * Set max concurrent tasks
   */
  setMaxConcurrent(max) {
    this.maxConcurrentTasks = Math.max(1, Math.min(10, max));
    console.log(`Max concurrent tasks set to ${this.maxConcurrentTasks}`);
    this.processQueue();
  }
}

// Initialize parallel task queue globally
window.ParallelTaskQueueManager = new ParallelTaskQueueManager();
