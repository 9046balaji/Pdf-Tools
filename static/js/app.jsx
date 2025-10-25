// Enhanced PDF Tool with PostgreSQL and User Authentication

const API_BASE_URL = window.location.origin;

// Import our enhanced components with fallbacks
const EnhancedPDFTools = window.EnhancedPDFTools || function FallbackComponent() {
    return React.createElement('div', {className: 'error-message'}, 
        'EnhancedPDFTools component not loaded correctly. Please check your console for errors.'
    );
};

/* ---------- Minimal accessible Login Modal ---------- */
function LoginModal({ visible, onClose, onSubmit }) {
  const refFirst = React.useRef(null);
  const [rememberMe, setRememberMe] = React.useState(!!localStorage.getItem('rememberUser'));
  
  React.useEffect(() => {
    if (!visible) return;
    const prev = document.activeElement;
    // focus first input for accessibility
    setTimeout(()=> refFirst.current?.focus(), 0);
    function onKey(e) { if (e.key === 'Escape') onClose(); }
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      prev?.focus?.();
    };
  }, [visible, onClose]);

  if (!visible) return null;
  
  function handleSubmit(e){
    e.preventDefault();
    const data = { 
      username: e.target.email.value, 
      password: e.target.password.value,
      rememberMe: rememberMe 
    };
    // placeholder: replace with real auth handler
    if (onSubmit) onSubmit(data);
  }

  return (
    <div className="modal-backdrop fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" onMouseDown={onClose} aria-hidden={false}>
      <div role="dialog" aria-modal="true" aria-label="Login" className="bg-white rounded-lg shadow-lg w-full max-w-md p-6" onMouseDown={e => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Login</h2>
          <button aria-label="Close login" onClick={onClose} className="p-1">✕</button>
        </div>

        <form onSubmit={handleSubmit}>
          <label className="block text-sm">
            <span className="sr-only">Email</span>
            <input 
              ref={refFirst} 
              name="email" 
              type="email" 
              required 
              placeholder="Email" 
              defaultValue={localStorage.getItem('userEmail') || ''}
              className="w-full p-2 rounded border mb-3" 
            />
          </label>
          <label className="block text-sm">
            <span className="sr-only">Password</span>
            <input name="password" type="password" required placeholder="Password" className="w-full p-2 rounded mb-4 border" />
          </label>
          
          <div className="flex items-center mb-4">
            <input 
              id="remember-me-modal" 
              name="remember-me" 
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="h-4 w-4 text-red-500 focus:ring-red-400 border-gray-300 rounded" 
            />
            <label htmlFor="remember-me-modal" className="ml-2 block text-sm text-gray-700">
              Remember me
            </label>
          </div>
          
          <div className="flex justify-end gap-2">
            <button type="button" onClick={onClose} className="px-3 py-1 rounded border">Cancel</button>
            <button type="submit" className="px-4 py-1 rounded bg-red-500 text-white">Sign in</button>
          </div>
        </form>
      </div>
    </div>
  );
}

/* ---------- Minimal Register Modal (similar behavior) ---------- */
function RegisterModal({ visible, onClose, onSubmit }) {
  const refFirst = React.useRef(null);
  React.useEffect(() => {
    if (!visible) return;
    const prev = document.activeElement;
    setTimeout(()=> refFirst.current?.focus(), 0);
    function onKey(e) { if (e.key === 'Escape') onClose(); }
    document.addEventListener('keydown', onKey);
    return () => {
      document.removeEventListener('keydown', onKey);
      prev?.focus?.();
    };
  }, [visible, onClose]);

  if (!visible) return null;
  
  function handleSubmit(e){
    e.preventDefault();
    const data = { 
      username: e.target.username.value,
      email: e.target.email.value, 
      password: e.target.password.value 
    };
    if (onSubmit) onSubmit(data);
  }

  return (
    <div className="modal-backdrop fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50" onMouseDown={onClose}>
      <div role="dialog" aria-modal="true" aria-label="Register" className="bg-white rounded-lg shadow-lg w-full max-w-md p-6" onMouseDown={e => e.stopPropagation()}>
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold">Create account</h2>
          <button aria-label="Close register" onClick={onClose} className="p-1">✕</button>
        </div>

        <form onSubmit={handleSubmit}>
          <input ref={refFirst} name="username" type="text" required placeholder="Username" className="w-full p-2 rounded border mb-3" />
          <input name="email" type="email" required placeholder="Email" className="w-full p-2 rounded border mb-3" />
          <input name="password" type="password" required placeholder="Password" className="w-full p-2 rounded mb-4 border" />
          <div className="flex justify-end gap-2">
            <button type="button" onClick={onClose} className="px-3 py-1 rounded border">Cancel</button>
            <button type="submit" className="px-4 py-1 rounded bg-red-500 text-white">Create</button>
          </div>
        </form>
      </div>
    </div>
  );
}

// Enhanced PDF Processing Tools
const ENHANCED_TOOLS = [
    {
        id: 'enhanced_merge',
        name: 'Enhanced Merge PDFs',
        description: 'Merge multiple PDFs with advanced validation',
        icon: '📄',
        category: 'enhanced',
        allowMultiple: true,
        options: [
            {
                type: 'multiselect',
                name: 'file_keys',
                label: 'Select PDFs to merge',
                required: true,
                placeholder: 'Choose multiple PDF files'
            }
        ]
    },
    {
        id: 'enhanced_split',
        name: 'Enhanced Split PDF',
        description: 'Split PDF into individual pages with validation',
        icon: '✂️',
        category: 'enhanced',
        allowMultiple: false,
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to split',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'enhanced_convert',
        name: 'Enhanced Convert',
        description: 'Convert between document formats with validation',
        icon: '🔄',
        category: 'enhanced',
        allowMultiple: false,
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select file to convert',
                required: true,
                placeholder: 'Choose a file'
            },
            {
                type: 'select',
                name: 'target_format',
                label: 'Target format',
                required: true,
                options: [
                    { value: 'pdf', label: 'PDF' },
                    { value: 'pptx', label: 'PowerPoint' },
                    { value: 'docx', label: 'Word Document' },
                    { value: 'xlsx', label: 'Excel Spreadsheet' },
                    { value: 'jpg', label: 'JPEG Image' }
                ]
            }
        ]
    },
    {
        id: 'enhanced_workflow',
        name: 'Enhanced Workflow',
        description: 'Execute complex PDF processing workflows',
        icon: '⚙️',
        category: 'enhanced',
        allowMultiple: false,
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF for workflow',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'multiselect',
                name: 'operations',
                label: 'Select operations',
                required: true,
                options: [
                    { value: 'rotate_pdf', label: 'Rotate PDF' },
                    { value: 'watermark_pdf', label: 'Add Watermark' },
                    { value: 'compress_pdf', label: 'Compress PDF' },
                    { value: 'add_page_numbers', label: 'Add Page Numbers' },
                    { value: 'protect_pdf', label: 'Protect PDF' }
                ]
            }
        ]
    },
    {
        id: 'enhanced_bulk',
        name: 'Enhanced Bulk Processing',
        description: 'Process multiple files with the same operation',
        icon: '📦',
        category: 'enhanced',
        allowMultiple: true,
        options: [
            {
                type: 'multiselect',
                name: 'file_keys',
                label: 'Select files for bulk processing',
                required: true,
                placeholder: 'Choose multiple files'
            },
            {
                type: 'select',
                name: 'operation',
                label: 'Select operation',
                required: true,
                options: [
                    { value: 'merge_pdfs', label: 'Merge PDFs' },
                    { value: 'split_pdf', label: 'Split PDFs' },
                    { value: 'compress_pdf', label: 'Compress PDFs' },
                    { value: 'rotate_pdf', label: 'Rotate PDFs' },
                    { value: 'watermark_pdf', label: 'Add Watermarks' }
                ]
            }
        ]
    },
    {
        id: 'rotate_pdf',
        name: 'Rotate PDF',
        description: 'Rotate PDF pages by specified degrees',
        icon: '🔄',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to rotate',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'select',
                name: 'rotation',
                label: 'Rotation angle',
                required: true,
                options: [
                    { value: 90, label: '90° Clockwise' },
                    { value: 180, label: '180°' },
                    { value: 270, label: '270° Clockwise' }
                ]
            },
            {
                type: 'multiselect',
                name: 'pages',
                label: 'Pages to rotate (leave empty for all)',
                required: false,
                placeholder: 'Select specific pages'
            }
        ]
    },
    {
        id: 'compress_pdf',
        name: 'Compress PDF',
        description: 'Reduce PDF file size with basic compression',
        icon: '🗜️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to compress',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'watermark_pdf',
        name: 'Add Watermark',
        description: 'Add text watermark to PDF pages',
        icon: '💧',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF for watermark',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'text',
                name: 'watermark_text',
                label: 'Watermark text',
                required: true,
                placeholder: 'Enter watermark text'
            },
            {
                type: 'number',
                name: 'opacity',
                label: 'Opacity (0.1 - 1.0)',
                required: false,
                min: 0.1,
                max: 1.0,
                step: 0.1,
                default: 0.3
            },
            {
                type: 'number',
                name: 'font_size',
                label: 'Font size',
                required: false,
                min: 8,
                max: 72,
                default: 36
            }
        ]
    },
    {
        id: 'protect_pdf',
        name: 'Protect PDF',
        description: 'Encrypt PDF with password protection',
        icon: '🔒',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to protect',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'password',
                name: 'user_password',
                label: 'User password',
                required: true,
                placeholder: 'Enter password for users'
            },
            {
                type: 'password',
                name: 'owner_password',
                label: 'Owner password (optional)',
                required: false,
                placeholder: 'Enter password for owners'
            }
        ]
    },
    {
        id: 'unlock_pdf',
        name: 'Unlock PDF',
        description: 'Remove password protection from PDF',
        icon: '🔓',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to unlock',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'password',
                name: 'password',
                label: 'Current password',
                required: true,
                placeholder: 'Enter current password'
            }
        ]
    },
    {
        id: 'add_page_numbers',
        name: 'Add Page Numbers',
        description: 'Add page numbers to PDF',
        icon: '🔢',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF for page numbers',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'number',
                name: 'start',
                label: 'Starting page number',
                required: false,
                min: 1,
                default: 1
            },
            {
                type: 'select',
                name: 'position',
                label: 'Page number position',
                required: false,
                options: [
                    { value: 'bottom-right', label: 'Bottom Right' },
                    { value: 'bottom-center', label: 'Bottom Center' }
                ],
                default: 'bottom-right'
            }
        ]
    },
    {
        id: 'validate_pdf_a',
        name: 'Validate PDF/A',
        description: 'Check PDF/A compliance',
        icon: '✅',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to validate',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'convert_to_pdf_a',
        name: 'Convert to PDF/A',
        description: 'Convert PDF to PDF/A format',
        icon: '📋',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to convert',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'word_to_pdf',
        name: 'Word to PDF',
        description: 'Convert Word documents to PDF',
        icon: '📝',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Word document',
                required: true,
                placeholder: 'Choose a .docx file'
            }
        ]
    },
    {
        id: 'powerpoint_to_pdf',
        name: 'PowerPoint to PDF',
        description: 'Convert PowerPoint presentations to PDF',
        icon: '📊',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PowerPoint file',
                required: true,
                placeholder: 'Choose a .pptx file'
            }
        ]
    },
    {
        id: 'excel_to_pdf',
        name: 'Excel to PDF',
        description: 'Convert Excel spreadsheets to PDF',
        icon: '📈',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Excel file',
                required: true,
                placeholder: 'Choose a .xlsx or .xls file'
            }
        ]
    },
    {
        id: 'html_to_pdf',
        name: 'HTML to PDF',
        description: 'Convert HTML files to PDF',
        icon: '🌐',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select HTML file',
                required: true,
                placeholder: 'Choose a .html or .htm file'
            }
        ]
    },
    {
        id: 'pdf_to_powerpoint',
        name: 'PDF to PowerPoint',
        description: 'Convert PDF to PowerPoint presentation',
        icon: '📊',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to convert',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'extract_images',
        name: 'Extract Images',
        description: 'Extract embedded images from PDF',
        icon: '🖼️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF for image extraction',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'repair_pdf',
        name: 'Repair PDF',
        description: 'Attempt to repair corrupted PDF files',
        icon: '🔧',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to repair',
                required: true,
                placeholder: 'Choose a PDF file'
            }
        ]
    },
    {
        id: 'sign_pdf',
        name: 'Sign PDF',
        description: 'Add digital signature to PDF',
        icon: '✍️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to sign',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'file',
                name: 'private_key_path',
                label: 'Private key file',
                required: true,
                accept: '.pem,.key'
            },
            {
                type: 'number',
                name: 'page_num',
                label: 'Page number for signature',
                required: true,
                min: 1,
                default: 1
            },
            {
                type: 'number',
                name: 'x',
                label: 'X coordinate',
                required: true,
                min: 0,
                max: 8.5,
                step: 0.1,
                default: 1
            },
            {
                type: 'number',
                name: 'y',
                label: 'Y coordinate',
                required: true,
                min: 0,
                max: 11,
                step: 0.1,
                default: 1
            }
        ]
    },
    {
        id: 'compare_pdfs',
        name: 'Compare PDFs',
        description: 'Compare two PDFs and show differences',
        icon: '🔍',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key1',
                label: 'First PDF',
                required: true,
                placeholder: 'Choose first PDF file'
            },
            {
                type: 'select',
                name: 'file_key2',
                label: 'Second PDF',
                required: true,
                placeholder: 'Choose second PDF file'
            }
        ]
    },
    {
        id: 'edit_pdf_add_text',
        name: 'Add Text to PDF',
        description: 'Add text overlay to specific PDF pages',
        icon: '✏️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to edit',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'number',
                name: 'page_num',
                label: 'Page number',
                required: true,
                min: 1,
                default: 1
            },
            {
                type: 'text',
                name: 'text',
                label: 'Text to add',
                required: true,
                placeholder: 'Enter text to add'
            },
            {
                type: 'number',
                name: 'x',
                label: 'X coordinate (inches)',
                required: true,
                min: 0,
                max: 8.5,
                step: 0.1,
                default: 1
            },
            {
                type: 'number',
                name: 'y',
                label: 'Y coordinate (inches)',
                required: true,
                min: 0,
                max: 11,
                step: 0.1,
                default: 1
            },
            {
                type: 'number',
                name: 'font_size',
                label: 'Font size',
                required: false,
                min: 8,
                max: 72,
                default: 12
            }
        ]
    },
    {
        id: 'fill_pdf_forms',
        name: 'Fill PDF Forms',
        description: 'Fill form fields in PDF documents',
        icon: '📋',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF with forms',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'json',
                name: 'field_data',
                label: 'Form field data (JSON)',
                required: true,
                placeholder: '{"field_name": "value"}'
            }
        ]
    },
    {
        id: 'annotate_pdf',
        name: 'Annotate PDF',
        description: 'Add annotations to PDF pages',
        icon: '📝',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to annotate',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'number',
                name: 'page_num',
                label: 'Page number',
                required: true,
                min: 1,
                default: 1
            },
            {
                type: 'select',
                name: 'annotation_type',
                label: 'Annotation type',
                required: true,
                options: [
                    { value: 'highlight', label: 'Highlight' },
                    { value: 'line', label: 'Line' }
                ]
            },
            {
                type: 'json',
                name: 'params',
                label: 'Annotation parameters (JSON)',
                required: true,
                placeholder: '{"x1": 0, "y1": 0, "x2": 1, "y2": 1, "color": "yellow"}'
            }
        ]
    },
    {
        id: 'redact_pdf',
        name: 'Redact PDF',
        description: 'Redact sensitive information from PDF',
        icon: '🚫',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to redact',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'number',
                name: 'page_num',
                label: 'Page number',
                required: true,
                min: 1,
                default: 1
            },
            {
                type: 'json',
                name: 'redactions',
                label: 'Redaction areas (JSON)',
                required: true,
                placeholder: '[[x1, y1, x2, y2], [x1, y1, x2, y2]]'
            }
        ]
    },
    {
        id: 'extract_text',
        name: 'Extract Text',
        description: 'Extract text content from PDF',
        icon: '📄',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF for text extraction',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'text',
                name: 'output_path',
                label: 'Output text file (optional)',
                required: false,
                placeholder: 'Leave empty to return text directly'
            }
        ]
    },
    {
        id: 'organize_pdf',
        name: 'Organize PDF',
        description: 'Reorganize PDF pages in custom order',
        icon: '📚',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF to organize',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'json',
                name: 'page_order',
                label: 'Page order (JSON array)',
                required: true,
                placeholder: '[1, 3, 2, 4]'
            }
        ]
    },
    {
        id: 'remove_pages',
        name: 'Remove Pages',
        description: 'Remove specific pages from PDF',
        icon: '🗑️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'json',
                name: 'pages_to_remove',
                label: 'Pages to remove (JSON array)',
                required: true,
                placeholder: '[2, 5, 8]'
            }
        ]
    },
    {
        id: 'extract_pages',
        name: 'Extract Pages',
        description: 'Extract specific pages from PDF',
        icon: '📄',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select PDF',
                required: true,
                placeholder: 'Choose a PDF file'
            },
            {
                type: 'json',
                name: 'pages',
                label: 'Pages to extract (JSON array)',
                required: true,
                placeholder: '[1, 3, 5]'
            }
        ]
    },
    {
        id: 'compress_image',
        name: 'Compress Image',
        description: 'Compress image files',
        icon: '🗜️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select image to compress',
                required: true,
                placeholder: 'Choose an image file'
            },
            {
                type: 'number',
                name: 'quality',
                label: 'Compression quality (1-100)',
                required: false,
                min: 1,
                max: 100,
                default: 80
            }
        ]
    },
    {
        id: 'resize_image',
        name: 'Resize Image',
        description: 'Resize image to specified dimensions',
        icon: '📏',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select image to resize',
                required: true,
                placeholder: 'Choose an image file'
            },
            {
                type: 'number',
                name: 'width',
                label: 'New width (pixels)',
                required: true,
                min: 1,
                default: 800
            },
            {
                type: 'number',
                name: 'height',
                label: 'New height (pixels)',
                required: true,
                min: 1,
                default: 600
            }
        ]
    },
    {
        id: 'crop_image',
        name: 'Crop Image',
        description: 'Crop image to specified area',
        icon: '✂️',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select image to crop',
                required: true,
                placeholder: 'Choose an image file'
            },
            {
                type: 'json',
                name: 'box',
                label: 'Crop box [left, top, right, bottom] (JSON array)',
                required: true,
                placeholder: '[100, 100, 500, 400]'
            }
        ]
    },
    {
        id: 'convert_image_format',
        name: 'Convert Image Format',
        description: 'Convert image to different format',
        icon: '🔄',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select image to convert',
                required: true,
                placeholder: 'Choose an image file'
            },
            {
                type: 'text',
                name: 'output_path',
                label: 'Output path with extension',
                required: true,
                placeholder: 'output.png'
            }
        ]
    },
    {
        id: 'ipynb_to_pdf',
        name: 'IPYNB to PDF',
        description: 'Convert Jupyter notebooks to PDF format',
        icon: '📓',
        category: 'enhanced',
        allowMultiple: false,
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Jupyter notebook',
                required: true,
                placeholder: 'Choose a .ipynb file'
            }
        ]
    },
    {
        id: 'ipynb_to_docx',
        name: 'IPYNB to DOCX',
        description: 'Convert Jupyter notebooks to Word documents',
        icon: '📝',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Jupyter notebook',
                required: true,
                placeholder: 'Choose a .ipynb file'
            }
        ]
    },
    {
        id: 'py_to_ipynb',
        name: 'Python to IPYNB',
        description: 'Convert Python files to Jupyter notebooks',
        icon: '🐍',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Python file',
                required: true,
                placeholder: 'Choose a .py file'
            }
        ]
    },
    {
        id: 'py_to_pdf',
        name: 'Python to PDF',
        description: 'Convert Python files to PDF with syntax highlighting',
        icon: '📄',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Python file',
                required: true,
                placeholder: 'Choose a .py file'
            }
        ]
    },
    {
        id: 'ipynb_to_py',
        name: 'IPYNB to Python',
        description: 'Extract Python code from Jupyter notebooks',
        icon: '💻',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Jupyter notebook',
                required: true,
                placeholder: 'Choose a .ipynb file'
            }
        ]
    },
    {
        id: 'py_to_docx',
        name: 'Python to DOCX',
        description: 'Convert Python files to Word documents with syntax highlighting',
        icon: '📝',
        category: 'enhanced',
        options: [
            {
                type: 'select',
                name: 'file_key',
                label: 'Select Python file',
                required: true,
                placeholder: 'Choose a .py file'
            }
        ]
    }
];

// Core Tools
const CORE_TOOLS = [
    {
        id: 'merge',
        name: 'Merge PDFs',
        description: 'Combine multiple PDF files into one document',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/></svg>,
        category: 'core',
        allowMultiple: true,
        options: []
    },
    {
        id: 'split',
        name: 'Split PDF',
        description: 'Split a PDF into multiple files by pages',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/></svg>,
        category: 'core',
        options: [
            {
                type: 'text',
                name: 'pages',
                label: 'Page Range (e.g., 1-3,5,7-9)',
                required: false,
                placeholder: 'Leave empty to split every page'
            }
        ]
    },
    {
        id: 'compress',
        name: 'Compress PDF',
        description: 'Reduce PDF file size while maintaining quality',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/></svg>,
        category: 'core',
        options: [
            {
                type: 'select',
                name: 'quality',
                label: 'Compression Quality',
                required: true,
                options: [
                    { value: 'low', label: 'Low (smaller file)' },
                    { value: 'medium', label: 'Medium (balanced)' },
                    { value: 'high', label: 'High (better quality)' }
                ]
            }
        ]
    },
    {
        id: 'rotate',
        name: 'Rotate PDF',
        description: 'Rotate PDF pages by 90, 180, or 270 degrees',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/></svg>,
        category: 'core',
        options: [
            {
                type: 'select',
                name: 'angle',
                label: 'Rotation Angle',
                required: true,
                options: [
                    { value: '90', label: '90° Clockwise' },
                    { value: '180', label: '180°' },
                    { value: '270', label: '270° Clockwise' }
                ]
            }
        ]
    },
    {
        id: 'pdf_to_word',
        name: 'PDF to Word',
        description: 'Convert your PDF files to editable DOCX documents',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M12 18v-6"/><path d="M12 12l-2-2"/><path d="M12 12l2-2"/></svg>,
        category: 'core',
        options: []
    },
    {
        id: 'pdf_to_excel',
        name: 'PDF to Excel',
        description: 'Extract tables from PDF and convert to Excel spreadsheet',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M8 13V7"/><path d="M12 13V7"/><path d="M16 13V7"/></svg>,
        category: 'core',
        options: []
    },
    {
        id: 'pdf_to_jpg',
        name: 'PDF to JPG',
        description: 'Convert PDF pages to high-quality JPG images',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="M21 15l-5-5L5 21"/></svg>,
        category: 'core',
        options: [
            {
                type: 'text',
                name: 'pages',
                label: 'Pages to Convert',
                required: false,
                placeholder: 'Leave empty for all pages (e.g., 1,3,5-7)'
            },
            {
                type: 'select',
                name: 'dpi',
                label: 'Image Quality (DPI)',
                required: true,
                options: [
                    { value: '100', label: '100 DPI (smaller files)' },
                    { value: '150', label: '150 DPI (balanced)' },
                    { value: '300', label: '300 DPI (high quality)' }
                ]
            }
        ]
    },
    {
        id: 'protect',
        name: 'Protect PDF',
        description: 'Add password protection and encrypt your PDF file',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>,
        category: 'core',
        options: [
            {
                type: 'password',
                name: 'password',
                label: 'Set Password',
                required: true,
                placeholder: 'Enter your password'
            }
        ]
    },
    {
        id: 'unlock',
        name: 'Unlock PDF',
        description: 'Remove password protection from encrypted PDFs',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path><path d="M12 11v6"/><path d="M12 11l-2-2"/><path d="M12 11l2-2"/></svg>,
        category: 'core',
        options: [
            {
                type: 'password',
                name: 'password',
                label: 'PDF Password',
                required: true,
                placeholder: 'Enter the PDF password'
            }
        ]
    },
    {
        id: 'watermark',
        name: 'Add Watermark',
        description: 'Stamp text or image watermarks over your PDF',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12 2L2 7l10 5 10-5-10-5z"/><path d="M2 17l10 5 10-5"/><path d="M2 12l10 5 10-5"/></svg>,
        category: 'core',
        options: [
            {
                type: 'text',
                name: 'text',
                label: 'Watermark Text',
                required: true,
                placeholder: 'e.g., CONFIDENTIAL, DRAFT, etc.'
            },
            {
                type: 'number',
                name: 'opacity',
                label: 'Opacity Level',
                required: true,
                options: [
                    { value: '0.1', label: 'Very Light (10%)' },
                    { value: '0.3', label: 'Light (30%)' },
                    { value: '0.5', label: 'Medium (50%)' },
                    { value: '0.7', label: 'Dark (70%)' }
                ]
            }
        ]
    },
    {
        id: 'page_numbers',
        name: 'Add Page Numbers',
        description: 'Automatically number all pages in your PDF',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/><path d="M12 18v-6"/><path d="M12 12l-2-2"/><path d="M12 12l2-2"/></svg>,
        category: 'core',
        options: [
            {
                type: 'number',
                name: 'start',
                label: 'Starting Number',
                required: false,
                placeholder: '1'
            },
            {
                type: 'select',
                name: 'position',
                label: 'Number Position',
                required: false,
                options: [
                    { value: 'bottom-right', label: 'Bottom Right' },
                    { value: 'bottom-center', label: 'Bottom Center' },
                    { value: 'bottom-left', label: 'Bottom Left' },
                    { value: 'top-right', label: 'Top Right' },
                    { value: 'top-center', label: 'Top Center' },
                    { value: 'top-left', label: 'Top Left' }
                ]
            }
        ]
    },
    {
        id: 'header_footer',
        name: 'Add Headers & Footers',
        description: 'Insert custom headers and footers on every page',
        icon: <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14,2 14,8 20,8"/><path d="M9 15h6"/><path d="M9 11h6"/><path d="M12 18v-6"/><path d="M12 12l-2-2"/><path d="M12 12l2-2"/></svg>,
        category: 'core',
        options: [
            {
                type: 'text',
                name: 'header',
                label: 'Header Text',
                required: false,
                placeholder: 'e.g., Company Name, Document Title'
            },
            {
                type: 'text',
                name: 'footer',
                label: 'Footer Text',
                required: false,
                placeholder: 'e.g., Page X of Y, Date, Copyright'
            }
        ]
    },
];

// Define AI tools placeholder (can be populated by advanced builds)
const AI_TOOLS = [];

// Update the tools array to include enhanced tools
const ALL_TOOLS = [...CORE_TOOLS, ...AI_TOOLS, ...ENHANCED_TOOLS];

// Make ALL_TOOLS available globally
if (typeof window !== 'undefined') {
    window.ALL_TOOLS = ALL_TOOLS;
}

// Safe icon renderer with graceful degradation
function renderIcon(icon, size = 48) {
    try {
        if (icon && typeof icon === 'object' && React.isValidElement(icon)) {
            return React.cloneElement(icon, { width: size, height: size });
        }
        if (typeof icon === 'string') {
            return React.createElement('span', { style: { fontSize: `${size}px`, lineHeight: 1 } }, icon);
        }
        // Fallback to a default icon
        return React.createElement('span', { style: { fontSize: `${size}px`, lineHeight: 1 } }, '📄');
    } catch (error) {
        // Log error and return fallback
        if (window.ErrorHandler) {
            window.ErrorHandler.logError(error, { operation: 'renderIcon' });
        }
        return React.createElement('span', { style: { fontSize: `${size}px`, lineHeight: 1 } }, '📄');
    }
}

// Add graceful degradation functions
function safeExecute(fn, fallback = null) {
    try {
        return fn();
    } catch (error) {
        if (window.ErrorHandler) {
            window.ErrorHandler.logError(error, { operation: 'safeExecute' });
        }
        return fallback;
    }
}

function safeRender(componentFn, fallbackComponent = null) {
    try {
        return componentFn();
    } catch (error) {
        if (window.ErrorHandler) {
            window.ErrorHandler.logError(error, { operation: 'safeRender' });
        }
        return fallbackComponent || React.createElement('div', {className: "error-message p-4 bg-red-100 border border-red-400 text-red-700 rounded"},
            'Failed to render component. Please try again later.'
        );
    }
}

// Enhanced ToolCard with graceful degradation
const ToolCard = ({ toolId, onSelect }) => {
    return safeRender(() => {
        const tool = ALL_TOOLS.find(t => t.id === toolId);
        const [isImageLoaded, setIsImageLoaded] = React.useState(false);

        // Handle case where tool is not found
        if (!tool) {
            return React.createElement('div', {className: "bg-white rounded-lg shadow-md p-5 border border-gray-200"},
                React.createElement('div', {className: "text-red-500 mb-3"},
                    React.createElement('span', {className: "bg-red-50 text-red-500 p-3 rounded-lg mr-3 flex-shrink-0"}, '⚠️')
                ),
                React.createElement('h3', {className: "text-lg font-semibold text-gray-800"}, `Unknown Tool (${toolId})`),
                React.createElement('p', {className: "text-gray-600 text-sm"}, "This tool is not available.")
            );
        }

        // Lazy load image when component is visible
        React.useEffect(() => {
            const observer = new IntersectionObserver((entries) => {
                entries.forEach(entry => {
                    if (entry.isIntersecting) {
                        setIsImageLoaded(true);
                        observer.disconnect();
                    }
                });
            }, { rootMargin: '200px' });
            
            const currentRef = document.getElementById(`tool-card-${toolId}`);
            if (currentRef) {
                observer.observe(currentRef);
            }
            
            return () => {
                if (currentRef) {
                    observer.unobserve(currentRef);
                }
            };
        }, [toolId]);
        
        return React.createElement('div', {
                id: `tool-card-${toolId}`,
                onClick: () => onSelect(toolId),
                onKeyDown: (e) => {
                    if (e.key === 'Enter' || e.key === ' ') {
                        e.preventDefault();
                        onSelect(toolId);
                    }
                },
                tabIndex: 0,
                role: "button",
                'aria-label': `Open ${tool.name}`,
                className: "bg-white rounded-lg shadow-md p-5 cursor-pointer hover:shadow-lg transition-all duration-200 border border-gray-200 hover:border-red-300 hover:-translate-y-1 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-300"
            },
            React.createElement('div', {className: "flex items-center mb-3"},
                React.createElement('div', {className: "bg-red-50 text-red-500 p-3 rounded-lg mr-3 flex-shrink-0"},
                    isImageLoaded ? renderIcon(tool.icon, 24) : React.createElement('div', {className: "w-6 h-6 bg-gray-200 rounded-full"})
                ),
                React.createElement('h3', {className: "text-lg font-semibold text-gray-800"}, tool.name)
            ),
            React.createElement('p', {className: "text-gray-600 text-sm"}, tool.description),
            tool.allowMultiple && React.createElement('span', {className: "inline-block mt-2 text-xs font-medium bg-blue-50 text-blue-600 rounded-full px-2 py-0.5"},
                "Supports multiple files"
            ),
            React.createElement('div', {className: "mt-3 text-right"},
                React.createElement('span', {className: "inline-flex items-center text-sm font-medium text-red-500 hover:text-red-600"},
                    "Use tool",
                    React.createElement('svg', {className: "ml-1 w-4 h-4", viewBox: "0 0 20 20", fill: "currentColor"},
                        React.createElement('path', {fillRule: "evenodd", d: "M10.293 5.293a1 1 0 011.414 0l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414-1.414L12.586 11H5a1 1 0 110-2h7.586l-2.293-2.293a1 1 0 010-1.414z", clipRule: "evenodd"})
                    )
                )
            )
        );
    });
};

// Enhanced search component with graceful degradation
const EnhancedSearchComponent = () => {
    const [searchValue, setSearchValue] = React.useState('');
    const [results, setResults] = React.useState([]);
    const [message, setMessage] = React.useState('');
    const [showResults, setShowResults] = React.useState(false);
    
    const handleSearch = (value) => {
        return safeExecute(() => {
            setSearchValue(value);
            setShowResults(true);
            
            if (!value.trim()) {
                setResults([]);
                setMessage('');
                setShowResults(false);
                return;
            }
            
            // Find matching tools
            const matches = ALL_TOOLS.filter(tool => 
                tool.name.toLowerCase().includes(value.toLowerCase()) || 
                tool.description.toLowerCase().includes(value.toLowerCase())
            );
            
            if (matches.length > 0) {
                setResults(matches);
                setMessage('');
            } else {
                setResults([]);
                setMessage(`No results found for "${value}"`);
            }
        }, () => {
            // Fallback for search errors
            setResults([]);
            setMessage('Search functionality is temporarily unavailable.');
        });
    };
    
    const handleAddItem = (toolId) => {
        return safeExecute(() => {
            // You can implement this to set the current tool or navigate to it
            if (window.setCurrentToolId) {
                window.setCurrentToolId(toolId);
            }
            setShowResults(false);
        }, () => {
            // Fallback for add item errors
            if (window.ErrorHandler) {
                window.ErrorHandler.showErrorNotification('Failed to select tool. Please try again.', { type: 'error' });
            }
        });
    };
    
    const handleSuggestNewTool = () => {
        return safeExecute(() => {
            // This could be extended to open a form or submit a suggestion
            alert(`Your suggestion for "${searchValue}" has been recorded. Thanks for helping us improve!`);
            setShowResults(false);
            setSearchValue('');
        }, () => {
            // Fallback for suggest tool errors
            if (window.ErrorHandler) {
                window.ErrorHandler.showErrorNotification('Failed to submit suggestion. Please try again.', { type: 'error' });
            }
        });
    };
    
    return safeRender(() => {
        return React.createElement('div', {className: "relative w-full sm:w-64"},
            // Search input
            React.createElement('div', {className: "relative"},
                React.createElement('input', {
                    type: "search",
                    value: searchValue,
                    onChange: (e) => handleSearch(e.target.value),
                    placeholder: "Search for any tool...",
                    className: "w-full pl-10 pr-4 py-2 border rounded-lg focus:ring focus:ring-red-200 focus:border-red-500 transition-colors"
                }),
                React.createElement('div', {className: "absolute left-3 top-2.5 text-gray-500"},
                    React.createElement('svg', {xmlns: "http://www.w3.org/2000/svg", width: "16", height: "16", fill: "currentColor", viewBox: "0 0 16 16"},
                        React.createElement('path', {d: "M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398h-.001c.03.04.062.078.098.115l3.85 3.85a1 1 0 0 0 1.415-1.414l-3.85-3.85a1.007 1.007 0 0 0-.115-.1zM12 6.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0z"})
                    )
                )
            ),
            
            // Results dropdown
            showResults && searchValue.trim() !== '' && React.createElement('div', {className: "absolute w-full mt-1 bg-white border rounded-lg shadow-lg z-50 max-h-80 overflow-y-auto"},
                results.length > 0 ? React.createElement('div', {className: "p-2"},
                    results.map(tool => 
                        React.createElement('div', {key: tool.id, className: "p-2 hover:bg-gray-50 rounded flex justify-between items-center"},
                            React.createElement('div', null,
                                React.createElement('div', {className: "font-medium"}, tool.name),
                                React.createElement('div', {className: "text-xs text-gray-500"}, tool.description)
                            ),
                            React.createElement('button', {
                                onClick: () => handleAddItem(tool.id),
                                className: "ml-2 px-3 py-1 bg-red-500 text-white text-sm rounded hover:bg-red-600"
                            }, "Select")
                        )
                    )
                ) : React.createElement('div', {className: "p-4 text-center"},
                    React.createElement('p', {className: "text-gray-600 mb-3"}, message),
                    React.createElement('button', {
                        onClick: handleSuggestNewTool,
                        className: "px-4 py-2 bg-red-500 text-white rounded hover:bg-red-600"
                    }, "Suggest \"" + searchValue + "\"")
                )
            )
        );
    }, () => {
        // Fallback component for search
        return React.createElement('div', {className: "relative w-full sm:w-64"},
            React.createElement('input', {
                type: "search",
                placeholder: "Search tools...",
                className: "w-full pl-4 pr-4 py-2 border rounded-lg focus:ring focus:ring-red-200 focus:border-red-500 transition-colors"
            })
        );
    });
};



// Reusable navigation bar to avoid duplicated header markup
function NavBar({ activeCategory, setActiveCategory, setSearchQuery, onOpenLogin, onOpenRegister, onToggleSettings, onToggleMobileMenu, mobileMenuOpen }) {
    return (
        <header className="sticky top-0 bg-white/95 backdrop-blur-sm z-40 border-b">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                <div className="flex items-center justify-between h-14">
                    <div className="flex items-center gap-4">
                        <a href="#" className="text-red-500 font-bold text-2xl flex items-center" aria-label="Home">
                            I<span className="text-red-400">❤️</span>PDF
                        </a>

                        <nav className="hidden lg:flex items-center gap-2" aria-label="Main menu">
                            <button onClick={() => setActiveCategory('organize')} className={`px-3 py-1 rounded-md text-sm ${activeCategory==='organize' ? 'bg-red-500 text-white' : 'hover:bg-gray-50'}`}>Organize</button>
                            <button onClick={() => setActiveCategory('optimize')} className={`px-3 py-1 rounded-md text-sm ${activeCategory==='optimize' ? 'bg-red-500 text-white' : 'hover:bg-gray-50'}`}>Optimize</button>
                            <button onClick={() => setActiveCategory('convert')} className={`px-3 py-1 rounded-md text-sm ${activeCategory==='convert' ? 'bg-red-500 text-white' : 'hover:bg-gray-50'}`}>Convert</button>
                            <button onClick={() => setActiveCategory('edit')} className={`px-3 py-1 rounded-md text-sm ${activeCategory==='edit' ? 'bg-red-500 text-white' : 'hover:bg-gray-50'}`}>Edit</button>
                            <button onClick={() => setActiveCategory('security')} className={`px-3 py-1 rounded-md text-sm ${activeCategory==='security' ? 'bg-red-500 text-white' : 'hover:bg-gray-50'}`}>Security</button>
                        </nav>
                    </div>

                    <div className="flex items-center gap-3 w-full max-w-2xl ml-4">
                        <div className="relative flex-1 hidden md:block">
                            <input aria-label="Search tools" type="search" onChange={(e)=>setSearchQuery(e.target.value)} placeholder="Search tools (merge, split, compress)..." className="w-full pl-10 pr-3 py-2 rounded-full border text-sm focus:outline-none focus:ring-2 focus:ring-red-200" />
                            <div className="absolute left-3 top-2.5 text-gray-400">
                                <svg width="16" height="16" viewBox="0 0 20 20" fill="currentColor"><path d="M12.9 14.32a8 8 0 111.414-1.414l4.387 4.387-1.414 1.414-4.387-4.387zM8 14a6 6 0 100-12 6 6 0 000 12z"/></svg>
                            </div>
                        </div>

                        <div className="flex items-center gap-2">
                            <button onClick={onOpenLogin} aria-label="Login" title="Login" className="p-2 rounded-md hover:bg-gray-50">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M12 12a4 4 0 100-8 4 4 0 000 8zM4 20a8 8 0 0116 0" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/></svg>
                            </button>

                            <button onClick={onOpenRegister} aria-label="Sign up" title="Sign up" className="px-3 py-1.5 bg-red-500 text-white rounded-md text-sm hover:bg-red-600">Sign up</button>

                            <button onClick={onToggleSettings} aria-label="Settings" title="Settings" className="p-2 rounded-md hover:bg-gray-50 hidden sm:inline">
                                <svg width="18" height="18" viewBox="0 0 24 24" fill="none"><path d="M12 15.5A3.5 3.5 0 1112 8.5a3.5 3.5 0 010 7zM19.4 15a1.65 1.65 0 00.33 1.82l.06.06a2 2 0 01-2.83 2.83l-.06-.06a1.65 1.65 0 00-1.82-.33 1.65 1.65 0 00-1 1.51V21a2 2 0 01-4 0v-.12a1.65 1.65 0 00-1-1.51 1.65 1.65 0 00-1.82.33l-.06.06a2 2 0 01-2.83-2.83l.06-.06a1.65 1.65 0 00.33-1.82 1.65 1.65 0 00-1.51-1H3a2 2 0 010-4h.12a1.65 1.65 0 001.51-1 1.65 1.65 0 00-.33-1.82l-.06-.06A2 2 0 017.7 2.7l.06.06a1.65 1.65 0 001.82.33H9a1.65 1.65 0 001-1.51V3a2 2 0 014 0v.12c0 .6.39 1.12 1 1.51h.42c.7.3 1.4.2 1.82-.33l.06-.06A2 2 0 0120.7 6.3l-.06.06a1.65 1.65 0 00-.33 1.82V9c.41.61.91 1 1.51 1H21a2 2 0 010 4h-.12c-.6 0-1.12.39-1.51 1z" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round"/></svg>
                            </button>

                            <button onClick={onToggleMobileMenu} className="md:hidden p-2" aria-expanded={mobileMenuOpen ? "true" : "false"}>
                                <svg width="20" height="20" viewBox="0 0 24 24"><path d="M3 6h18M3 12h18M3 18h18" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round"/></svg>
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </header>
    );
}

function formatBytes(bytes, decimals = 2) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const dm = decimals < 0 ? 0 : decimals;
    const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB', 'PB', 'EB', 'ZB', 'YB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
}

function App() {
    // Authentication state
    const [isAuthenticated, setIsAuthenticated] = React.useState(false);
    const [currentUser, setCurrentUser] = React.useState(null);
    const [showLogin, setShowLogin] = React.useState(false);
    const [showRegister, setShowRegister] = React.useState(false);
    const [showForgotPassword, setShowForgotPassword] = React.useState(false);
    const [showSetNewPassword, setShowSetNewPassword] = React.useState(false);
    const [showMobileLogin, setShowMobileLogin] = React.useState(false);
    const [resetEmail, setResetEmail] = React.useState('');
    const [loginFormData, setLoginFormData] = React.useState(null);
    
    // App state
    const [currentToolId, setCurrentToolId] = React.useState(null);
    const [activeCategory, setActiveCategory] = React.useState('all');
    const [searchQuery, setSearchQuery] = React.useState('');
    const [collapsed, setCollapsed] = React.useState({ pdf: false, enhanced: false });
    const [showSettings, setShowSettings] = React.useState(false);
    const [teams, setTeams] = React.useState([{ id: 't1', name: 'My Team' }]);
    const [language, setLanguage] = React.useState('EN');
    
    // Make setCurrentToolId available globally for the EnhancedSearchComponent
    if (typeof window !== 'undefined') {
        window.setCurrentToolId = setCurrentToolId;
    }
    
    // Filter tools based on active category and search query with graceful degradation
    const filteredTools = React.useMemo(() => {
        return safeExecute(() => {
            let filtered = activeCategory === 'all' 
                ? ALL_TOOLS 
                : ALL_TOOLS.filter(t => (t.category || 'pdf') === activeCategory);
                
            if (searchQuery) {
                const query = searchQuery.toLowerCase();
                filtered = filtered.filter(t => 
                    t.name.toLowerCase().includes(query) || 
                    t.description.toLowerCase().includes(query)
                );
            }
            
            return filtered;
        }, () => {
            // Fallback - return all tools
            return ALL_TOOLS;
        });
    }, [activeCategory, searchQuery]);
    
    const toggleCollapse = (key) => setCollapsed(prev => ({ ...prev, [key]: !prev[key] }));
    const [files, setFiles] = React.useState([]);
    const [options, setOptions] = React.useState({});
    const [status, setStatus] = React.useState('idle');
    const [progress, setProgress] = React.useState(0);
    const [errorMessage, setErrorMessage] = React.useState('');
    const [result, setResult] = React.useState(null);
    
    // Refs
    const fileInputRef = React.useRef(null);
    const [mobileMenuOpen, setMobileMenuOpen] = React.useState(false);

    // Enhanced task polling with better error handling
    const pollCoreTask = React.useCallback((taskId, onProgress) => {
        let isCancelled = false;
        
        const promise = new Promise((resolve, reject) => {
            const startedAt = Date.now();
            const interval = setInterval(async () => {
                if (isCancelled) {
                    clearInterval(interval);
                    return;
                }
                
                try {
                    const res = await RetryHandler.executeWithRetry(() => 
                        fetch(`${API_BASE_URL}/task/${taskId}`, { 
                            credentials: 'include',
                            headers: { 'Accept': 'application/json' }
                        })
                    );
                    
                    if (isCancelled) {
                        clearInterval(interval);
                        return;
                    }
                    
                    if (!res.ok) {
                        clearInterval(interval);
                        const error = new Error(`HTTP ${res.status}: ${res.statusText}`);
                        error.status = res.status;
                        throw error;
                    }
                    
                    const data = await res.json();
                    if (data.status === 'SUCCESS') {
                        clearInterval(interval);
                        resolve(data.result);
                    } else if (data.status === 'FAILURE') {
                        clearInterval(interval);
                        const error = new Error(data.error || 'Task failed');
                        error.category = ErrorHandler.ERROR_CATEGORIES.SERVER;
                        throw error;
                    } else if (data.status === 'PROGRESS' && typeof onProgress === 'function') {
                        onProgress(data.progress || 0);
                    }
                    
                    if (Date.now() - startedAt > 5 * 60 * 1000) { // 5m timeout
                        clearInterval(interval);
                        const error = new Error('Task timeout');
                        error.category = ErrorHandler.ERROR_CATEGORIES.TIMEOUT;
                        throw error;
                    }
                } catch (e) {
                    if (!isCancelled) {
                        clearInterval(interval);
                        reject(e);
                    }
                }
            }, 1500);
            
            // Add timeout
            const timeout = setTimeout(() => {
                if (!isCancelled) {
                    clearInterval(interval);
                    const error = new Error('Polling timed out after 5 minutes');
                    error.category = ErrorHandler.ERROR_CATEGORIES.TIMEOUT;
                    reject(error);
                }
            }, 5 * 60 * 1000);
            
            // Return cleanup function
            promise.cancel = () => {
                isCancelled = true;
                clearInterval(interval);
                clearTimeout(timeout);
            };
        });
        
        return promise;
    }, []);

    // Simple i18n placeholder
    const t = React.useCallback((key) => {
        const dict = {
            EN: {
                welcome: 'Welcome',
                everyTool: 'Every tool you need to work with PDFs in one place',
                settings: 'Settings',
                logout: 'Logout',
                allTools: 'All Tools',
                pdfTools: 'PDF Tools',
                enhanced: 'Enhanced',
                allPdf: 'All PDF',
                allEnhanced: 'All Enhanced',
                quickActions: 'Quick Actions',
                emptyTools: 'No tools found for this category.'
            }
        };
        return (dict[language] && dict[language][key]) || key;
    }, [language]);

    // Check authentication status on mount
    React.useEffect(() => {
        checkAuthStatus();
    }, []);

    const checkAuthStatus = async () => {
        try {
            console.log('Checking authentication status...');
            // First try the lightweight check
            let response = await RetryHandler.executeWithRetry(() => 
                fetch(`${API_BASE_URL}/auth/check`, { 
                    credentials: 'include',
                    headers: { 'Accept': 'application/json' }
                })
            );
            console.log('Auth check (/auth/check) status:', response.status);
            if (response.ok) {
                const data = await response.json();
                if (data.authenticated) {
                    setCurrentUser(data.user);
                    setIsAuthenticated(true);
                    return;
                }
            }
            // Fallback to /profile (older servers)
            response = await RetryHandler.executeWithRetry(() => 
                fetch(`${API_BASE_URL}/profile`, { 
                    credentials: 'include',
                    headers: { 'Accept': 'application/json' }
                })
            );
            console.log('Auth check fallback (/profile) status:', response.status);
            if (response.ok) {
                const userData = await response.json();
                setCurrentUser(userData);
                setIsAuthenticated(true);
            } else {
                setIsAuthenticated(false);
                setCurrentUser(null);
                
                // Check if we have remembered credentials
                const rememberUser = localStorage.getItem('rememberUser');
                const userEmail = localStorage.getItem('userEmail');
                
                // If we have remembered user, show login modal pre-filled
                if (rememberUser && userEmail) {
                    console.log('Found remembered user, preparing auto-login prompt');
                    // Pre-fill the login form with the saved email
                    setLoginFormData({ username: userEmail, password: '' });
                    setShowLogin(true);
                }
            }
        } catch (error) {
            console.error('Authentication check failed:', error.message);
            ErrorHandler.logError(error, { operation: 'checkAuthStatus' });
            
            // Show user-friendly error message
            const category = ErrorHandler.categorizeError(error);
            const message = ErrorHandler.getUserFriendlyMessage(error, category);
            ErrorHandler.showErrorNotification(message, { 
                type: 'error',
                details: 'Authentication check failed'
            });
            
            setIsAuthenticated(false);
            setCurrentUser(null);
        }
    };

    const handleLogin = async (credentials) => {
        try {
            console.log('Attempting login with:', credentials);
            
            // Extract rememberMe from credentials
            const { rememberMe, ...loginData } = credentials;
            
            const response = await RetryHandler.executeWithRetry(() => 
                fetch(`${API_BASE_URL}/login`, {
                    method: 'POST',
                    headers: { 
                        'Content-Type': 'application/json',
                        // Add a header to indicate remember me preference
                        'X-Remember-Me': rememberMe ? 'true' : 'false'
                    },
                    body: JSON.stringify(loginData),
                    credentials: 'include'
                })
            );
            
            console.log('Login response status:', response.status);
            console.log('Login response headers:', response.headers);
            
            const responseText = await response.text();
            console.log('Login response text:', responseText);
            
            let responseData;
            try {
                responseData = JSON.parse(responseText);
            } catch (parseError) {
                console.error('Failed to parse JSON response:', parseError);
                throw new Error(`Server returned invalid JSON: ${responseText.substring(0, 100)}`);
            }
            
            if (response.ok) {
                console.log('Login successful:', responseData);
                
                // Store the remember me preference in localStorage if selected
                if (rememberMe) {
                    localStorage.setItem('rememberUser', 'true');
                    // You might want to store the user username for convenience
                    localStorage.setItem('userEmail', credentials.username);
                } else {
                    // Clear any saved preferences if not checked
                    localStorage.removeItem('rememberUser');
                    localStorage.removeItem('userEmail');
                }
                
                setIsAuthenticated(true);
                setShowLogin(false);
                checkAuthStatus();
            } else {
                console.error('Login failed:', responseData);
                const error = new Error(responseData.error || 'Login failed');
                error.status = response.status;
                throw error;
            }
        } catch (error) {
            console.error('Login error:', error);
            ErrorHandler.logError(error, { operation: 'handleLogin' });
            
            // Show user-friendly error message
            const category = ErrorHandler.categorizeError(error);
            const message = ErrorHandler.getUserFriendlyMessage(error, category);
            ErrorHandler.showErrorNotification(message, { 
                type: 'error',
                details: 'Login failed'
            });
        }
    };

    const handleRegister = async (userData) => {
        try {
            console.log('Attempting registration with:', userData);
            console.log('JSON payload:', JSON.stringify(userData));
            
            const response = await RetryHandler.executeWithRetry(() => 
                fetch(`${API_BASE_URL}/register`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(userData)
                })
            );
            
            console.log('Registration response status:', response.status);
            console.log('Registration response headers:', Object.fromEntries([...response.headers]));
            
            const responseText = await response.text();
            console.log('Registration response text:', responseText);
            
            let responseData;
            try {
                responseData = JSON.parse(responseText);
                console.log('Parsed registration response:', responseData);
            } catch (parseError) {
                console.error('Failed to parse JSON response:', parseError);
                throw new Error(`Server returned invalid JSON: ${responseText.substring(0, 100)}`);
            }
            
            if (response.ok) {
                console.log('Registration successful:', responseData);
                ErrorHandler.showErrorNotification('Registration successful! Please log in.', { 
                    type: 'success'
                });
                setShowRegister(false);
                setShowLogin(true);
            } else {
                console.error('Registration failed:', responseData);
                const error = new Error(responseData.error || 'Registration failed');
                error.status = response.status;
                throw error;
            }
        } catch (error) {
            console.error('Registration error:', error);
            ErrorHandler.logError(error, { operation: 'handleRegister' });
            
            // Show user-friendly error message
            const category = ErrorHandler.categorizeError(error);
            const message = ErrorHandler.getUserFriendlyMessage(error, category);
            ErrorHandler.showErrorNotification(message, { 
                type: 'error',
                details: 'Registration failed'
            });
        }
    };

    const handleLogout = async () => {
        try {
            await fetch(`${API_BASE_URL}/logout`, { credentials: 'include' });
            setIsAuthenticated(false);
            setCurrentUser(null);
        } catch (error) {
            console.error('Logout error:', error);
        }
    };

    const currentTool = React.useMemo(() => currentToolId ? ALL_TOOLS.find(t => t.id === currentToolId) : null, [currentToolId]);

    // Reset state when tool changes
    const resetState = React.useCallback(() => {
        setCurrentToolId(null);
        setFiles([]);
        setOptions({});
        setStatus('idle');
        setProgress(0);
        setErrorMessage('');
        setResult(null);
    }, []);

    // Initialize options when tool changes
    React.useEffect(() => {
        if (currentTool && currentTool.options && currentTool.options.length > 0) {
            const defaultOptions = currentTool.options.reduce((acc, opt) => {
                if (opt.type === 'select' && opt.options && opt.options.length > 0) {
                    acc[opt.name] = opt.options[0].value;
                } else if (opt.type === 'multiselect') {
                    acc[opt.name] = [];
                } else if (opt.type === 'password') {
                    acc[opt.name] = '';
                } else if (opt.type === 'text') {
                    acc[opt.name] = '';
                } else if (opt.type === 'number') {
                    acc[opt.name] = opt.default || '';
                } else if (opt.type === 'json') {
                    acc[opt.name] = opt.placeholder || '{}';
                } else if (opt.type === 'file') {
                    acc[opt.name] = null;
                }
                return acc;
            }, {});
            setOptions(defaultOptions);
        }
    }, [currentTool]);

    // Helper function to get accepted file types for a tool
    const getAcceptedFileTypes = React.useCallback((tool) => {
        if (!tool) return ['application/pdf'];
        
        // Default to PDF for most tools
        const pdfTools = [
            'merge', 'split', 'compress', 'rotate', 'protect', 'unlock', 'watermark',
            'pdf_to_word', 'pdf_to_excel', 'pdf_to_jpg', 'pdf_to_powerpoint',
            'extract_images', 'enhanced_merge', 'enhanced_split',
            'validate_pdf_a', 'convert_to_pdf_a', 'extract_text', 'repair_pdf',
            'sign_pdf', 'compare_pdfs', 'edit_pdf_add_text', 'fill_pdf_forms',
            'annotate_pdf', 'redact_pdf', 'organize_pdf', 'remove_pages', 
            'extract_pages', 'add_page_numbers', 'header_footer'
        ];
        
        // Tools that accept Word documents
        if (tool.id === 'word_to_pdf') {
            return ['application/vnd.openxmlformats-officedocument.wordprocessingml.document', 'application/msword'];
        }
        
        // Tools that accept PowerPoint presentations
        if (tool.id === 'powerpoint_to_pdf') {
            return ['application/vnd.openxmlformats-officedocument.presentationml.presentation', 'application/vnd.ms-powerpoint'];
        }
        
        // Tools that accept Excel spreadsheets
        if (tool.id === 'excel_to_pdf') {
            return ['application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'application/vnd.ms-excel'];
        }
        
        // Tools that accept images
        if (['compress_image', 'resize_image', 'crop_image', 'convert_image_format'].includes(tool.id)) {
            return ['image/jpeg', 'image/png', 'image/gif', 'image/webp'];
        }
        
        // Tools that accept Jupyter notebooks
        if (['ipynb_to_pdf', 'ipynb_to_docx', 'ipynb_to_py'].includes(tool.id)) {
            return ['application/x-ipynb+json', 'application/octet-stream'];
        }
        
        // Tools that accept Python files
        if (['py_to_ipynb', 'py_to_pdf', 'py_to_docx'].includes(tool.id)) {
            return ['text/x-python', 'application/x-python', 'text/plain'];
        }
        
        // Tools that accept HTML files
        if (tool.id === 'html_to_pdf') {
            return ['text/html'];
        }
        
        // Default to PDF for all other tools
        if (pdfTools.includes(tool.id)) {
            return ['application/pdf'];
        }
        
        // For enhanced_convert and other tools that might handle multiple formats
        return ['application/pdf', 'application/x-ipynb+json', 'text/x-python', 
                'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
                'application/vnd.openxmlformats-officedocument.presentationml.presentation',
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'image/jpeg', 'image/png', 'text/html'];
    }, []);

    // Helper function to get a user-friendly name for a file type
    const getFileTypeName = React.useCallback((mimeType) => {
        const fileTypeMap = {
            'application/pdf': 'PDF',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'Word',
            'application/msword': 'Word',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PowerPoint',
            'application/vnd.ms-powerpoint': 'PowerPoint',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel',
            'application/vnd.ms-excel': 'Excel',
            'application/x-ipynb+json': 'Jupyter Notebook',
            'application/octet-stream': 'Jupyter Notebook',
            'text/x-python': 'Python',
            'application/x-python': 'Python',
            'text/plain': 'Text',
            'image/jpeg': 'JPEG image',
            'image/png': 'PNG image',
            'image/gif': 'GIF image',
            'image/webp': 'WebP image',
            'text/html': 'HTML'
        };
        return fileTypeMap[mimeType] || mimeType;
    }, []);

    // Check file extension as a fallback for MIME type issues
    const isValidFileByExtension = React.useCallback((filename, toolId) => {
        const extension = filename.split('.').pop().toLowerCase();
        
        if (['ipynb_to_pdf', 'ipynb_to_docx', 'ipynb_to_py'].includes(toolId) && extension === 'ipynb') {
            return true;
        }
        
        if (['py_to_ipynb', 'py_to_pdf', 'py_to_docx'].includes(toolId) && extension === 'py') {
            return true;
        }
        
        if (toolId === 'word_to_pdf' && ['doc', 'docx'].includes(extension)) {
            return true;
        }
        
        if (toolId === 'powerpoint_to_pdf' && ['ppt', 'pptx'].includes(extension)) {
            return true;
        }
        
        if (toolId === 'excel_to_pdf' && ['xls', 'xlsx'].includes(extension)) {
            return true;
        }
        
        if (toolId === 'html_to_pdf' && ['html', 'htm'].includes(extension)) {
            return true;
        }
        
        if (['compress_image', 'resize_image', 'crop_image', 'convert_image_format'].includes(toolId) && 
            ['jpg', 'jpeg', 'png', 'gif', 'webp'].includes(extension)) {
            return true;
        }
        
        return false;
    }, []);

    const handleFilesAdded = React.useCallback((newFiles) => {
        if (!currentTool) {
            alert("Please select a tool first.");
            return;
        }
        
        // Get accepted file types for the current tool
        const acceptedTypes = getAcceptedFileTypes(currentTool);
        
        // Filter files based on accepted types and file extensions
        const validFiles = newFiles.filter(file => 
            acceptedTypes.includes(file.type) || 
            isValidFileByExtension(file.name, currentTool.id)
        );
        
        // Show error if any files were filtered out
        if (validFiles.length !== newFiles.length) {
            const fileTypeNames = acceptedTypes.map(getFileTypeName);
            const uniqueTypeNames = [...new Set(fileTypeNames)];
            
            alert(`For the ${currentTool.name} tool, only ${uniqueTypeNames.join(', ')} files are allowed.`);
        }
        
        // Add valid files to the state
        if (currentTool && !currentTool.allowMultiple) {
            setFiles(validFiles.slice(0, 1));
        } else {
            setFiles(prev => [...prev, ...validFiles]);
        }
        
        // Reset file input
        if (fileInputRef.current) {
            fileInputRef.current.value = "";
        }
    }, [currentTool, getAcceptedFileTypes, getFileTypeName, isValidFileByExtension]);

    const handleRemoveFile = React.useCallback((index) => {
        setFiles(prev => prev.filter((_, i) => i !== index));
    }, []);
    
    // Core API interaction logic with enhanced error handling and graceful degradation
    const handleSubmit = async () => {
        if (files.length === 0) return;
        
        // Reset error state
        resetErrorState();
        
        // Check server health before processing with graceful degradation
        try {
            // Try the standard health endpoint first
            let healthResponse = await window.RetryHandler.executeWithRetry(() => 
                fetch(`${API_BASE_URL}/health`, { 
                    credentials: 'include',
                    headers: { 'Cache-Control': 'no-cache' }
                })
            );
            
            // If that fails, try the backup health endpoint
            if (!healthResponse.ok) {
                console.log("Primary health check failed, trying backup endpoint...");
                healthResponse = await window.RetryHandler.executeWithRetry(() => 
                    fetch(`${API_BASE_URL}/healthz`, { 
                        credentials: 'include',
                        headers: { 'Cache-Control': 'no-cache' }
                    })
                );
            }
            
            // If both health checks fail, we can still try to proceed but warn the user
            if (!healthResponse.ok) {
                const warningMessage = "Server health check failed. The service may be experiencing issues, but we'll try to process your request anyway.";
                console.warn(warningMessage);
                if (window.ErrorHandler) {
                    window.ErrorHandler.showErrorNotification(warningMessage, { type: 'warning' });
                }
            }
        } catch (error) {
            console.error("Health check failed:", error);
            // Even if health check fails, we can still try to proceed
            const warningMessage = "Unable to verify server status. We'll try to process your request anyway.";
            if (window.ErrorHandler) {
                const category = window.ErrorHandler.categorizeError(error);
                const userMessage = window.ErrorHandler.getUserFriendlyMessage(error, category);
                window.ErrorHandler.showErrorNotification(warningMessage + " " + userMessage, { type: 'warning' });
            }
        }
        
        setStatus('uploading');
        setErrorMessage('');
        setResult(null);
        setProgress(0);

        try {
            // Step 1: Upload all files with retry logic
            const uploadPromises = files.map(async (file, index) => {
                const formData = new FormData();
                formData.append('file', file);
                
                // Get CSRF token from meta tag
                const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                
                const uploadResponse = await window.RetryHandler.executeWithRetry(() => {
                    const headers = {};
                    if (csrfToken) {
                        headers['X-CSRFToken'] = csrfToken;
                    }
                    
                    return fetch(`${API_BASE_URL}/upload`, {
                        method: 'POST',
                        body: formData,
                        credentials: 'include',
                        headers: headers
                    });
                });
                
                if (!uploadResponse.ok) {
                    const errText = await uploadResponse.text();
                    const error = new Error(`Upload failed for ${file.name}: ${errText}`);
                    error.status = uploadResponse.status;
                    throw error;
                }
                
                setProgress(prev => prev + (50 / files.length));
                return uploadResponse.json();
            });

            const uploadResults = await Promise.all(uploadPromises);
            const fileKeys = uploadResults.map(res => res.file.filename);

            // Step 2: Start the processing task
            setStatus('processing');
            setProgress(50);

            let task_id;
            
            // Enhanced error handling for process endpoint
            let processResponse;
            
            const processPayload = {
                command: currentToolId,
                file_keys: fileKeys,
                params: options,
            };
            
            // Get CSRF token from meta tag
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
            
            // Add CSRF token to payload
            if (csrfToken) {
                processPayload.csrf_token = csrfToken;
            }
            
            console.log("Processing request payload:", JSON.stringify(processPayload, null, 2));
            
            processResponse = await window.RetryHandler.executeWithRetry(() => {
                const headers = { 
                    'Content-Type': 'application/json'
                };
                if (csrfToken) {
                    headers['X-CSRFToken'] = csrfToken;
                }
                
                return fetch(`${API_BASE_URL}/process`, {
                    method: 'POST',
                    headers: headers,
                    body: JSON.stringify(processPayload),
                    credentials: 'include'
                });
            });

            if (!processResponse.ok) {
                let errText = await processResponse.text();
                console.error("Process response error:", processResponse.status, errText);
                
                // Provide more helpful error message
                if (processResponse.status === 500) {
                    errText = "The server encountered an internal error. This might be due to file format issues, server load, or unsupported operations. Please try a different file or try again later.";
                }
                
                const error = new Error(`Processing failed: ${errText}`);
                error.status = processResponse.status;
                throw error;
            }

            const processData = await processResponse.json();
            task_id = processData.task_id;

            // Improved task polling with timeout and error handling
            const pollTask = (taskId) => new Promise((resolve, reject) => {
                const startTime = Date.now();
                const maxWaitTime = 5 * 60 * 1000; // 5 minutes
                
                const interval = setInterval(async () => {
                    try {
                        if (Date.now() - startTime > maxWaitTime) {
                            clearInterval(interval);
                            const error = new Error("Task timed out after 5 minutes");
                            error.category = window.ErrorHandler ? window.ErrorHandler.ERROR_CATEGORIES.TIMEOUT : 'timeout';
                            return reject(error);
                        }
                        
                        // Get CSRF token from meta tag for task status request
                        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                        
                        const statusResponse = await window.RetryHandler.executeWithRetry(() => {
                            const headers = { 
                                'Cache-Control': 'no-cache'
                            };
                            if (csrfToken) {
                                headers['X-CSRFToken'] = csrfToken;
                            }
                            
                            return fetch(`${API_BASE_URL}/task/${taskId}`, { 
                                credentials: 'include',
                                headers: headers
                            });
                        });
                        
                        if (!statusResponse.ok) {
                            clearInterval(interval);
                            const errText = await statusResponse.text();
                            const error = new Error(`Failed to get task status: ${errText}`);
                            error.status = statusResponse.status;
                            return reject(error);
                        }
                        
                        const data = await statusResponse.json();
                        console.log("Task status:", JSON.stringify(data, null, 2));
                        
                        if (data.status === 'SUCCESS' || data.status === 'completed') {
                            clearInterval(interval);
                            setProgress(100);
                            resolve(data.result || data);
                        } else if (data.status === 'FAILURE' || data.status === 'failed') {
                            clearInterval(interval);
                            const error = new Error(data.error || 'Task failed without a specific error.');
                            error.category = window.ErrorHandler ? window.ErrorHandler.ERROR_CATEGORIES.SERVER : 'server';
                            reject(error);
                        } else if (data.status === 'PROGRESS' || data.status === 'processing') {
                            setProgress(50 + (data.progress || 0) / 2);
                        } else if (data.status === 'PENDING') {
                            // Task is still pending, wait for it
                            setProgress(25);
                        }
                    } catch (error) {
                        console.error("Error polling task:", error);
                        // Don't reject immediately on polling errors, just log and continue
                        // Only reject if we've been trying for too long
                        if (Date.now() - startTime > maxWaitTime) {
                            clearInterval(interval);
                            reject(error);
                        }
                    }
                }, 2000);
            });

            const taskResult = await pollTask(task_id);
            setResult(taskResult);
            setStatus('success');
        } catch (error) {
            console.error("An error occurred:", error);
            if (window.ErrorHandler) {
                window.ErrorHandler.logError(error, { operation: 'handleSubmit' });
                
                // Show user-friendly error message
                const category = window.ErrorHandler.categorizeError(error);
                const message = window.ErrorHandler.getUserFriendlyMessage(error, category);
                
                setErrorState({
                    hasError: true,
                    message: message,
                    category: category,
                    details: error.message || 'Processing failed',
                    retryable: category === window.ErrorHandler.ERROR_CATEGORIES.NETWORK || 
                              category === window.ErrorHandler.ERROR_CATEGORIES.TIMEOUT ||
                              category === window.ErrorHandler.ERROR_CATEGORIES.SERVER
                });
                
                setErrorMessage(message);
            } else {
                // Fallback error handling without ErrorHandler
                setErrorMessage(error.message || "An unknown error occurred during processing");
            }
            setStatus('error');
        }
    };
    
    const handleRetry = () => {
        // If we have a specific error that's retryable, try to retry the operation
        if (errorState.retryable) {
            // Reset states and try again
            setStatus('idle');
            setErrorMessage('');
            resetErrorState();
            handleSubmit();
        } else {
            // Just reset to initial state
            setStatus('idle');
            setErrorMessage('');
            resetErrorState();
        }
    };

    // Render Logic
    if (!isAuthenticated) {
        return (
            <div className="min-h-screen bg-gray-50 font-sans">
                <header className="bg-white shadow-sm">
                    <div className="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8 text-center">
                        <h1 className="text-3xl font-bold text-gray-900">PDF Tool</h1>
                        <p className="mt-2 text-lg text-gray-600">Professional PDF processing with user accounts</p>
                    </div>
                </header>
                
                <main className="max-w-md mx-auto py-12 px-4">
                    {showLogin ? (
                        <LoginForm 
                            onLogin={handleLogin} 
                            onSwitchToRegister={() => setShowRegister(true)} 
                            onForgotPassword={() => setShowForgotPassword(true)}
                            onMobileLogin={() => setShowMobileLogin(true)}
                            initialData={loginFormData}
                        />
                    ) : showRegister ? (
                        <RegisterForm onRegister={handleRegister} onSwitchToLogin={() => setShowLogin(true)} />
                    ) : showForgotPassword ? (
                        <RequestResetView 
                            onBackToLogin={() => setShowForgotPassword(false)} 
                            onResetSent={(email) => {
                                setResetEmail(email);
                                setShowForgotPassword(false);
                                setShowSetNewPassword(true);
                            }} 
                        />
                    ) : showSetNewPassword ? (
                        <SetNewPasswordView 
                            email={resetEmail} 
                            onPasswordReset={() => {
                                setShowSetNewPassword(false);
                                setShowLogin(true);
                            }} 
                            onBackToLogin={() => setShowSetNewPassword(false)} 
                        />
                    ) : showMobileLogin ? (
                        <MobileLoginView 
                            onBackToLogin={() => setShowMobileLogin(false)} 
                            onLoginSuccess={(user) => {
                                setCurrentUser(user);
                                setIsAuthenticated(true);
                                setShowMobileLogin(false);
                            }} 
                        />
                    ) : (
                        <div className="text-center">
                            <button 
                                onClick={() => setShowLogin(true)}
                                className="bg-red-500 text-white px-8 py-3 rounded-lg font-semibold hover:bg-red-600 transition-colors mr-4"
                            >
                                Login
                            </button>
                            <button 
                                onClick={() => setShowRegister(true)}
                                className="bg-gray-500 text-white px-8 py-3 rounded-lg font-semibold hover:bg-gray-600 transition-colors"
                            >
                                Register
                            </button>
                        </div>
                    )}
                </main>
            </div>
        );
    }

    // Home View: Show all available tools
    if (!currentTool) {
        return React.createElement('div', {className: "min-h-screen bg-gray-50 font-sans"},
            React.createElement(NavBar, {
                activeCategory: activeCategory,
                setActiveCategory: setActiveCategory,
                setSearchQuery: setSearchQuery,
                onOpenLogin: () => setShowLogin(true),
                onOpenRegister: () => setShowRegister(true),
                onToggleSettings: () => setShowSettings(prev=>!prev),
                onToggleMobileMenu: () => setMobileMenuOpen(prev=>!prev),
                mobileMenuOpen: mobileMenuOpen
            }),
            mobileMenuOpen && (
                <div className="md:hidden bg-white border-t p-4 space-y-2">
                    {Object.entries(MENU_TOOLS).map(([category, tools]) => (
                        <div key={category}>
                            <h3 className="font-bold text-gray-500 text-sm uppercase tracking-wider px-2 py-1">{category}</h3>
                            {tools.map(tool => (
                                <a key={tool.id} href="#" onClick={(e)=>{e.preventDefault(); setCurrentToolId(tool.id); setMobileMenuOpen(false);}} className="block py-2 px-2 rounded-md hover:bg-red-50">{tool.name}</a>
                            ))}
                        </div>
                    ))}
                </div>
            ),
            <div className="max-w-7xl mx-auto py-12 px-4 sm:px-6 lg:px-8">
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
                    {filteredTools.map(tool => (
                        <ToolCard 
                            key={tool.id} 
                            tool={tool} 
                            onToolSelect={() => setCurrentToolId(tool.id)} 
                        />
                    ))}
                </div>
            </div>
        );
    }
    
    // Tool View: The main interface for a selected tool
    return React.createElement('div', {className: "min-h-screen bg-gray-100 flex flex-col items-center justify-center p-4 font-sans"},
        React.createElement('div', {className: "w-full max-w-2xl"},
            React.createElement('div', {className: "flex justify-between items-center mb-4"},
                React.createElement('h1', {className: "text-2xl font-bold text-gray-900"}, currentTool.name),
                React.createElement('button', {
                    className: "bg-red-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-red-600 transition-colors",
                    onClick: resetState
                }, "Reset")
            ),
            React.createElement('div', {className: "mb-4"},
                React.createElement('p', {className: "text-gray-600"}, currentTool.description)
            ),
            React.createElement('div', {className: "mb-4"},
                React.createElement('label', {className: "block text-gray-700 font-bold mb-2"}, "Files"),
                React.createElement('div', {className: "flex items-center"},
                    React.createElement('input', {
                        type: "file",
                        ref: fileInputRef,
                        className: "hidden",
                        onChange: (e) => handleFilesAdded(e.target.files)
                    }),
                    React.createElement('button', {
                        className: "bg-gray-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-gray-600 transition-colors",
                        onClick: () => fileInputRef.current.click()
                    }, "Add Files"),
                    React.createElement('span', {className: "ml-2 text-gray-600"}, files.length > 0 ? `${files.length} files selected` : "No files selected")
                ),
                files.length > 0 && (
                    <div className="mt-2">
                        {files.map((file, index) => (
                            <div key={index} className="flex items-center justify-between bg-gray-200 p-2 rounded-lg mb-2">
                                <span className="text-gray-700">{file.name}</span>
                                <button 
                                    className="bg-red-500 text-white px-2 py-1 rounded-lg font-semibold hover:bg-red-600 transition-colors"
                                    onClick={() => handleRemoveFile(index)}
                                >
                                    Remove
                                </button>
                            </div>
                        ))}
                    </div>
                )
            ),
            React.createElement('div', {className: "mb-4"},
                React.createElement('label', {className: "block text-gray-700 font-bold mb-2"}, "Options"),
                React.createElement('div', {className: "grid grid-cols-1 sm:grid-cols-2 gap-4"},
                    currentTool.options.map(option => (
                        <div key={option.name} className="mb-4">
                            <label className="block text-gray-700 font-bold mb-2">{option.label}</label>
                            {option.type === 'select' && (
                                <select 
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                                >
                                    {option.options.map(opt => (
                                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                                    ))}
                                </select>
                            )}
                            {option.type === 'multiselect' && (
                                <select 
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: Array.from(e.target.selectedOptions, opt => opt.value) }))}
                                    multiple
                                >
                                    {option.options.map(opt => (
                                        <option key={opt.value} value={opt.value}>{opt.label}</option>
                                    ))}
                                </select>
                            )}
                            {option.type === 'password' && (
                                <input 
                                    type="password"
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                                />
                            )}
                            {option.type === 'text' && (
                                <input 
                                    type="text"
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                                />
                            )}
                            {option.type === 'number' && (
                                <input 
                                    type="number"
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                                />
                            )}
                            {option.type === 'json' && (
                                <textarea 
                                    className="w-full px-4 py-2 border rounded-lg"
                                    value={options[option.name]}
                                    onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                                />
                            )}
                            {option.type === 'file' && (
                                <div className="flex items-center">
                                    <input 
                                        type="file"
                                        className="hidden"
                                        onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.files[0] }))}
                                    />
                                    <button 
                                        className="bg-gray-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-gray-600 transition-colors"
                                        onClick={() => fileInputRef.current.click()}
                                    >
                                        Add File
                                    </button>
                                    <span className="ml-2 text-gray-600">
                                        {options[option.name] ? options[option.name].name : "No file selected"}
                                    </span>
                                </div>
                            )}
                        </div>
                    ))
                )
            ),
            React.createElement('div', {className: "mb-4"},
                React.createElement('button', {
                    className: "bg-red-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-red-600 transition-colors",
                    onClick: handleSubmit,
                    disabled: status === 'processing' || status === 'uploading'
                }, status === 'processing' || status === 'uploading' ? "Processing..." : "Process Files")
            ),
            React.createElement('div', {className: "mb-4"},
                status === 'error' && (
                    <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded relative">
                        <span className="block sm:inline">{errorMessage}</span>
                        <span className="absolute top-0 bottom-0 right-0 px-4 py-3">
                            <svg onClick={handleRetry} className="fill-current h-6 w-6 text-red-500 cursor-pointer" role="button" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><path d="M10 12a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm0-6a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/></svg>
                        </span>
                    </div>
                ),
                status === 'success' && (
                    <div className="bg-green-100 border border-green-400 text-green-700 px-4 py-3 rounded relative">
                        <span className="block sm:inline">Processing completed successfully!</span>
                        <span className="absolute top-0 bottom-0 right-0 px-4 py-3">
                            <svg onClick={handleRetry} className="fill-current h-6 w-6 text-green-500 cursor-pointer" role="button" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><path d="M10 12a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm0-6a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/></svg>
                        </span>
                    </div>
                ),
                status === 'processing' && (
                    <div className="bg-blue-100 border border-blue-400 text-blue-700 px-4 py-3 rounded relative">
                        <span className="block sm:inline">Processing in progress...</span>
                        <span className="absolute top-0 bottom-0 right-0 px-4 py-3">
                            <svg onClick={handleRetry} className="fill-current h-6 w-6 text-blue-500 cursor-pointer" role="button" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><path d="M10 12a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm0-6a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/></svg>
                        </span>
                    </div>
                ),
                status === 'uploading' && (
                    <div className="bg-blue-100 border border-blue-400 text-blue-700 px-4 py-3 rounded relative">
                        <span className="block sm:inline">Uploading files...</span>
                        <span className="absolute top-0 bottom-0 right-0 px-4 py-3">
                            <svg onClick={handleRetry} className="fill-current h-6 w-6 text-blue-500 cursor-pointer" role="button" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20"><path d="M10 12a2 2 0 1 1 0-4 2 2 0 0 1 0 4zm0-6a2 2 0 1 1 0 4 2 2 0 0 1 0-4z"/></svg>
                        </span>
                    </div>
                )
            ),
            React.createElement('div', {className: "mb-4"},
                status === 'success' && 
                    React.createElement('div', {className: "bg-white rounded-lg shadow-lg p-4"},
                        React.createElement('h2', {className: "text-xl font-bold mb-4"}, "Result"),
                        React.createElement('pre', {className: "bg-gray-100 p-4 rounded-lg overflow-auto"},
                            JSON.stringify(result, null, 2)
                        )
                    )
            )
        )
    );
}
    
    // Tool View: The main interface for a selected tool
    return (
        React.createElement('div', {className: "min-h-screen bg-gray-100 flex flex-col items-center justify-center p-4 font-sans"},
            React.createElement('div', {className: "w-full max-w-2xl"},
                React.createElement('div', {className: "flex items-center justify-between mb-6"},
                    React.createElement('button', 
                        {
                            onClick: resetState,
                            className: "flex items-center text-gray-600 hover:text-gray-900 font-semibold"
                        },
                        React.createElement('svg', 
                            {
                                xmlns: "http://www.w3.org/2000/svg",
                                width: "24",
                                height: "24",
                                viewBox: "0 0 24 24",
                                fill: "none",
                                stroke: "currentColor",
                                strokeWidth: "2",
                                strokeLinecap: "round",
                                strokeLinejoin: "round",
                                className: "mr-2"
                            },
                            React.createElement('path', {d: "M19 12H5"}),
                            React.createElement('path', {d: "m12 19-7-7 7-7"})
                        ),
                        "Back to all tools"
                    ),
                    React.createElement('span', {className: "text-sm text-gray-500"}, "Logged in as ", currentUser?.username)
                ),
                
                React.createElement('div', {className: "bg-white rounded-xl shadow-lg p-8"},
                    React.createElement('div', {className: "text-center mb-8"},
                        React.createElement('h1', {className: "text-3xl font-bold text-gray-800"}, currentTool.name),
                        React.createElement('p', {className: "text-gray-500 mt-2"}, currentTool.description)
                    ),
                    
                    React.createElement('input', 
                        {
                            type: "file",
                            ref: fileInputRef,
                            className: "hidden",
                            onChange: (e) => handleFilesAdded(Array.from(e.target.files)),
                            multiple: currentTool.allowMultiple,
                            accept: ".pdf,.ipynb,.py,.docx,.pptx,.xlsx,.xls,.html,.htm,.jpg,.jpeg,.png,.gif"
                        }
                    ),
                    
                    status === 'idle' && (
                        React.createElement(React.Fragment, null,
                            files.length === 0 ? (
                                React.createElement(Dropzone, 
                                    {
                                        onFilesAdded: handleFilesAdded,
                                        tool: currentTool,
                                        onSelectClick: () => fileInputRef.current.click()
                                    }
                                )
                            ) : (
                                React.createElement('div', null,
                                    files.map((file, index) => 
                                        React.createElement(FileItem, 
                                            {
                                                key: index,
                                                file: file,
                                                onRemove: () => handleRemoveFile(index)
                                            }
                                        )
                                    ),
                                    currentTool.allowMultiple && (
                                        React.createElement('button', 
                                            {
                                                onClick: () => fileInputRef.current.click(),
                                                className: "w-full mt-4 py-3 bg-gray-200 text-gray-700 font-semibold rounded-md hover:bg-gray-300 transition-colors"
                                            },
                                            "Add more files"
                                        )
                                    )
                                )
                            ),
                            
                            files.length > 0 && (
                                React.createElement(React.Fragment, null,
                                    React.createElement(ToolOptions, 
                                        {
                                            tool: currentTool,
                                            options: options,
                                            setOptions: setOptions
                                        }
                                    ),
                                    files.length > 1 && (
                                        React.createElement('div', {className: "relative mt-2"},
                                            React.createElement('details', null,
                                                React.createElement('summary', {className: "cursor-pointer inline-flex items-center gap-2 px-3 py-2 border rounded bg-white"}, "Process ", React.createElement('span', {className: "text-gray-400"}, "▼")),
                                                React.createElement('div', {className: "absolute mt-2 w-48 bg-white border rounded shadow z-10"},
                                                    React.createElement('button', 
                                                        {
                                                            onClick: async () => {
                                                                // Merge PDFs
                                                                setStatus('processing');
                                                                try {
                                                                    const formDataResults = await Promise.all(files.map(async (file) => {
                                                                        const fd = new FormData(); fd.append('file', file);
                                                                        const r = await fetch(`${API_BASE_URL}/upload`, { method:'POST', body: fd, credentials:'include' });
                                                                        if(!r.ok) throw new Error(await r.text());
                                                                        return r.json();
                                                                    }));
                                                                    const keys = formDataResults.map(r => r.file.filename);
                                                                    // Get CSRF token from meta tag
                                                                    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                                                                    
                                                                    // Create payload with CSRF token
                                                                    const payload = { 
                                                                        command: 'merge', 
                                                                        file_keys: keys, 
                                                                        params: {} 
                                                                    };
                                                                    
                                                                    // Add CSRF token if available
                                                                    if (csrfToken) {
                                                                        payload.csrf_token = csrfToken;
                                                                    }
                                                                    
                                                                    const resp = await fetch(`${API_BASE_URL}/process`, { 
                                                                        method: 'POST', 
                                                                        headers: {
                                                                            'Content-Type': 'application/json',
                                                                            ...(csrfToken ? { 'X-CSRFToken': csrfToken } : {})
                                                                        }, 
                                                                        credentials: 'include', 
                                                                        body: JSON.stringify(payload) 
                                                                    });
                                                                    if(!resp.ok) throw new Error(await resp.text());
                                                                    const { task_id } = await resp.json();
                                                                    const poll = (taskId) => new Promise((resolve, reject) => {
                                                                        const i = setInterval(async () => {
                                                                            const s = await fetch(`${API_BASE_URL}/task/${taskId}`, { credentials:'include' });
                                                                            if(!s.ok){ clearInterval(i); return reject(new Error(await s.text())); }
                                                                            const d = await s.json();
                                                                            if(d.status==='SUCCESS'){ clearInterval(i); setProgress(100); resolve(d.result); }
                                                                        }, 1500);
                                                                    });
                                                                    const taskRes = await poll(task_id);
                                                                    setResult(taskRes); setStatus('success');
                                                                } catch(err){
                                                                    setErrorMessage(err.message||String(err)); setStatus('error');
                                                                }
                                                            },
                                                            className: "block w-full text-left px-3 py-2 hover:bg-gray-50"
                                                        },
                                                        "Merge PDFs"
                                                    ),
                                                    React.createElement('button', 
                                                        {
                                                            onClick: async () => {
                                                                if(files.length<1) return;
                                                                setStatus('processing');
                                                                try {
                                                                    const fd = new FormData(); fd.append('file', files[0]);
                                                                    const up = await fetch(`${API_BASE_URL}/upload`, { method:'POST', body: fd, credentials:'include' });
                                                                    if(!up.ok) throw new Error(await up.text());
                                                                    const upData = await up.json();
                                                                    const key = upData.file.filename;
                                                                    // Get CSRF token from meta tag
                                                                    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                                                                    
                                                                    // Create payload with CSRF token
                                                                    const payload = { 
                                                                        command: 'compress', 
                                                                        file_keys: [key], 
                                                                        params: {} 
                                                                    };
                                                                    
                                                                    // Add CSRF token if available
                                                                    if (csrfToken) {
                                                                        payload.csrf_token = csrfToken;
                                                                    }
                                                                    
                                                                    const resp = await fetch(`${API_BASE_URL}/process`, { 
                                                                        method: 'POST', 
                                                                        headers: {
                                                                            'Content-Type': 'application/json',
                                                                            ...(csrfToken ? { 'X-CSRFToken': csrfToken } : {})
                                                                        }, 
                                                                        credentials: 'include', 
                                                                        body: JSON.stringify(payload) 
                                                                    });
                                                                    if(!resp.ok) throw new Error(await resp.text());
                                                                    const { task_id } = await resp.json();
                                                                    const poll = (taskId) => new Promise((resolve, reject) => {
                                                                        const i = setInterval(async () => {
                                                                            const s = await fetch(`${API_BASE_URL}/task/${taskId}`, { credentials:'include' });
                                                                            if(!s.ok){ clearInterval(i); return reject(new Error(await s.text())); }
                                                                            const d = await s.json();
                                                                            if(d.status==='SUCCESS'){ clearInterval(i); setProgress(100); resolve(d.result); }
                                                                        }, 1500);
                                                                    });
                                                                    const taskRes = await poll(task_id);
                                                                    setResult(taskRes); setStatus('success');
                                                                } catch(err){ setErrorMessage(err.message||String(err)); setStatus('error'); }
                                                            },
                                                            className: "block w-full text-left px-3 py-2 hover:bg-gray-50"
                                                        },
                                                        "Compress"
                                                    )
                                                )
                                            )
                                        )
                                    ),
                                    React.createElement('button',
                                        {
                                            onClick: handleSubmit,
                                            className: "w-full mt-8 py-4 bg-red-500 text-white text-lg font-bold rounded-lg hover:bg-red-600 transition-colors shadow-md"
                                        },
                                        currentTool.name
                                    )
                                )
                            )
                        )
                    ),
                currentTool.options && currentTool.options.length > 0 ? 
                    React.createElement('div', {className: "space-y-4"},
                        currentTool.options.map(option => 
                            React.createElement('div', {key: option.name, className: "flex items-center"},
                                React.createElement('label', {className: "w-1/3 text-gray-700 font-bold"}, option.label),
                                option.type === 'text' && 
                                    React.createElement('input', 
                                        {
                                            type: "text", 
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))
                                        }
                                    ),
                                option.type === 'number' && 
                                    React.createElement('input', 
                                        {
                                            type: "number", 
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))
                                        }
                                    ),
                                option.type === 'select' && 
                                    React.createElement('select', 
                                        {
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))
                                        },
                                        option.options.map(opt => 
                                            React.createElement('option', {key: opt.value, value: opt.value}, opt.label)
                                        )
                                    ),
                                option.type === 'multiselect' && 
                                    React.createElement('select', 
                                        {
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: Array.from(e.target.selectedOptions, opt => opt.value) })),
                                            multiple: true
                                        },
                                        option.options.map(opt => 
                                            React.createElement('option', {key: opt.value, value: opt.value}, opt.label)
                                        )
                                    ),
                                option.type === 'password' && 
                                    React.createElement('input', 
                                        {
                                            type: "password", 
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))
                                        }
                                    ),
                                option.type === 'json' && 
                                    React.createElement('textarea', 
                                        {
                                            className: "w-2/3 p-2 border rounded-lg",
                                            value: options[option.name],
                                            onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))
                                        }
                                    ),
                                option.type === 'file' && 
                                    React.createElement('div', {className: "flex items-center"},
                                        React.createElement('input', 
                                            {
                                                type: "file", 
                                                className: "hidden",
                                                onChange: (e) => setOptions(prev => ({ ...prev, [option.name]: e.target.files[0] }))
                                            }
                                        ),
                                        React.createElement('button', 
                                            {
                                                className: "bg-gray-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-gray-600 transition-colors",
                                                onClick: () => fileInputRef.current.click()
                                            },
                                            "Add File"
                                        ),
                                        options[option.name] && 
                                            React.createElement('span', {className: "ml-2 text-gray-600"}, options[option.name].name)
                                )
                            )
                        )
                    ) : 
                    React.createElement('div', {className: "text-gray-600"}, "No options available for this tool.")
            ),
            React.createElement('div', {className: "mb-4"},
                React.createElement('button', {
                    className: "bg-red-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-red-600 transition-colors",
                    onClick: handleSubmit,
                    disabled: status === 'processing' || status === 'uploading'
                }, status === 'processing' || status === 'uploading' ? "Processing..." : "Submit"),
                status === 'error' && (
                    React.createElement('div', {className: "mt-2 text-red-500"},
                        errorMessage
                    )
                ),
                status === 'success' && (
                    React.createElement('div', {className: "mt-2 text-green-500"},
                        result
                    )
                ),
                status === 'error' && errorState.retryable && (
                    React.createElement('div', {className: "mt-2"},
                        React.createElement('button', 
                            {
                                className: "bg-gray-500 text-white px-4 py-2 rounded-lg font-semibold hover:bg-gray-600 transition-colors",
                                onClick: handleRetry
                            },
                            "Retry"
                        )
                    )
                )
            )
        )
    );
}

// Tool View: The main interface for a selected tool
// Using JSX syntax instead of mixed React.createElement and JSX
return (
    <div className="min-h-screen bg-gray-100 flex flex-col items-center justify-center p-4 font-sans">
        <div className="w-full max-w-2xl">
            <div className="flex items-center justify-between mb-6">
                <button onClick={resetState} className="flex items-center text-gray-600 hover:text-gray-900 font-semibold">
                    <svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="mr-2"><path d="M19 12H5"></path><path d="m12 19-7-7 7-7"></path></svg>
                    Back to all tools
                </button>
                <span className="text-sm text-gray-500">Logged in as {currentUser?.username}</span>
            </div>

            <div className="bg-white rounded-xl shadow-lg p-8">
                <div className="text-center mb-8">
                    <h1 className="text-3xl font-bold text-gray-800">{currentTool.name}</h1>
                    <p className="text-gray-500 mt-2">{currentTool.description}</p>
                </div>

                <input
                    type="file"
                    ref={fileInputRef}
                    className="hidden"
                    onChange={(e) => handleFilesAdded(Array.from(e.target.files))}
                    multiple={currentTool.allowMultiple}
                    accept=".pdf,.ipynb,.py,.docx,.pptx,.xlsx,.xls,.html,.htm,.jpg,.jpeg,.png,.gif"
                />

                {status === 'idle' && (
                    <>
                        {files.length === 0 ? (
                            <Dropzone onFilesAdded={handleFilesAdded} tool={currentTool} onSelectClick={() => fileInputRef.current.click()}/>
                        ) : (
                            <div>
                                {files.map((file, index) => (
                                    <FileItem key={index} file={file} onRemove={() => handleRemoveFile(index)} />
                                ))}
                                {currentTool.allowMultiple && (
                                    <button onClick={() => fileInputRef.current.click()} className="w-full mt-4 py-3 bg-gray-200 text-gray-700 font-semibold rounded-md hover:bg-gray-300 transition-colors">
                                        Add more files
                                    </button>
                                )}
                            </div>
                        )}

                        {files.length > 0 && (
                            <>
                                <ToolOptions tool={currentTool} options={options} setOptions={setOptions} />
                                {files.length > 1 && (
                                    <div className="relative mt-2">
                                        <details>
                                            <summary className="cursor-pointer inline-flex items-center gap-2 px-3 py-2 border rounded bg-white">Process <span className="text-gray-400">▼</span></summary>
                                            <div className="absolute mt-2 w-48 bg-white border rounded shadow z-10">
                                                <button onClick={async ()=>{
                                                    // Merge PDFs
                                                    setStatus('processing');
                                                    try {
                                                        const formDataResults = await Promise.all(files.map(async (file)=>{
                                                            const fd = new FormData(); fd.append('file', file);
                                                            const r = await fetch(`${API_BASE_URL}/upload`, { method:'POST', body: fd, credentials:'include' });
                                                            if(!r.ok) throw new Error(await r.text());
                                                            return r.json();
                                                        }));
                                                        const keys = formDataResults.map(r=> r.file.filename);
                                                        // Get CSRF token from meta tag
                                                        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                                                        
                                                        // Create payload with CSRF token
                                                        const payload = { 
                                                            command: 'merge', 
                                                            file_keys: keys, 
                                                            params: {} 
                                                        };
                                                        
                                                        // Add CSRF token if available
                                                        if (csrfToken) {
                                                            payload.csrf_token = csrfToken;
                                                        }
                                                        
                                                        const resp = await fetch(`${API_BASE_URL}/process`, { 
                                                            method: 'POST', 
                                                            headers: {
                                                                'Content-Type': 'application/json',
                                                                ...(csrfToken ? { 'X-CSRFToken': csrfToken } : {})
                                                            }, 
                                                            credentials: 'include', 
                                                            body: JSON.stringify(payload) 
                                                        });
                                                        if(!resp.ok) throw new Error(await resp.text());
                                                        const { task_id } = await resp.json();
                                                        const poll = (taskId) => new Promise((resolve, reject)=>{
                                                            const i = setInterval(async ()=>{
                                                                const s = await fetch(`${API_BASE_URL}/task/${taskId}`, { credentials:'include' });
                                                                if(!s.ok){ clearInterval(i); return reject(new Error(await s.text())); }
                                                                const d = await s.json();
                                                                if(d.status==='SUCCESS'){ clearInterval(i); setProgress(100); resolve(d.result); }
                                                            }, 1500);
                                                        });
                                                        const taskRes = await poll(task_id);
                                                        setResult(taskRes); setStatus('success');
                                                    } catch(err){
                                                        setErrorMessage(err.message||String(err)); setStatus('error');
                                                    }
                                                }} className="block w-full text-left px-3 py-2 hover:bg-gray-50">Merge PDFs</button>
                                                <button onClick={async ()=>{
                                                    if(files.length<1) return;
                                                    setStatus('processing');
                                                    try {
                                                        const fd = new FormData(); fd.append('file', files[0]);
                                                        const up = await fetch(`${API_BASE_URL}/upload`, { method:'POST', body: fd, credentials:'include' });
                                                        if(!up.ok) throw new Error(await up.text());
                                                        const upData = await up.json();
                                                        const key = upData.file.filename;
                                                        // Get CSRF token from meta tag
                                                        const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
                                                        
                                                        // Create payload with CSRF token
                                                        const payload = { 
                                                            command: 'compress', 
                                                            file_keys: [key], 
                                                            params: {} 
                                                        };
                                                        
                                                        // Add CSRF token if available
                                                        if (csrfToken) {
                                                            payload.csrf_token = csrfToken;
                                                        }
                                                        
                                                        const resp = await fetch(`${API_BASE_URL}/process`, { 
                                                            method: 'POST', 
                                                            headers: {
                                                                'Content-Type': 'application/json',
                                                                ...(csrfToken ? { 'X-CSRFToken': csrfToken } : {})
                                                            }, 
                                                            credentials: 'include', 
                                                            body: JSON.stringify(payload) 
                                                        });
                                                        if(!resp.ok) throw new Error(await resp.text());
                                                        const { task_id } = await resp.json();
                                                        const poll = (taskId) => new Promise((resolve, reject)=>{
                                                            const i = setInterval(async ()=>{
                                                                const s = await fetch(`${API_BASE_URL}/task/${taskId}`, { credentials:'include' });
                                                                if(!s.ok){ clearInterval(i); return reject(new Error(await s.text())); }
                                                                const d = await s.json();
                                                                if(d.status==='SUCCESS'){ clearInterval(i); setProgress(100); resolve(d.result); }
                                                            }, 1500);
                                                        });
                                                        const taskRes = await poll(task_id);
                                                        setResult(taskRes); setStatus('success');
                                                    } catch(err){ setErrorMessage(err.message||String(err)); setStatus('error'); }
                                                }} className="block w-full text-left px-3 py-2 hover:bg-gray-50">Compress</button>
                                            </div>
                                        </details>
                                    </div>
                                )}
                                <button
                                    onClick={handleSubmit}
                                    className="w-full mt-8 py-4 bg-red-500 text-white text-lg font-bold rounded-lg hover:bg-red-600 transition-colors shadow-md"
                                >
                                    {currentTool.name}
                                </button>
                            </>
                        )}
                        
                        {status === 'processing' && (
                            <div className="mt-6">
                                <div className="w-full bg-gray-200 rounded-full h-2.5">
                                    <div className="bg-red-500 h-2.5 rounded-full" style={{ width: `${progress}%` }}></div>
                                </div>
                                <p className="text-center mt-2 text-gray-600">Processing... {Math.round(progress)}%</p>
                            </div>
                        )}
                        
                        {status === 'success' && result && (
                            <div className="mt-6 p-4 bg-green-50 border border-green-200 rounded-lg">
                                <h3 className="text-lg font-semibold text-green-800 mb-2">Success!</h3>
                                <p className="text-green-700 mb-4">Your file has been processed successfully.</p>
                                <a 
                                    href={`${API_BASE_URL}${result.download_url}`} 
                                    download 
                                    className="inline-block px-4 py-2 bg-green-500 text-white rounded-md hover:bg-green-600 transition-colors"
                                >
                                    Download Result
                                </a>
                            </div>
                        )}
                        
                        {status === 'error' && (
                            <div className="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg">
                                <h3 className="text-lg font-semibold text-red-800 mb-2">Error</h3>
                                <p className="text-red-700 mb-4">{errorMessage}</p>
                                <button 
                                    onClick={() => {
                                        setStatus('idle');
                                        setErrorMessage('');
                                    }}
                                    className="px-4 py-2 bg-red-500 text-white rounded-md hover:bg-red-600 transition-colors"
                                >
                                    Try Again
                                </button>
                            </div>
                        )}
                    </>
                )}
            </div>
        </div>
    </div>
);

// Authentication Components
const LoginForm = ({ onLogin, onSwitchToRegister, onForgotPassword, onMobileLogin, initialData }) => {
    const [formData, setFormData] = React.useState(initialData || { username: '', password: '' });
    const [rememberMe, setRememberMe] = React.useState(!!localStorage.getItem('rememberUser'));

    const handleSubmit = (e) => {
        e.preventDefault();
        onLogin({ ...formData, rememberMe });
    };

    return (
        <div className="bg-white rounded-lg shadow-md p-8">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">Login</h2>
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Username</label>
                    <input
                        type="text"
                        value={formData.username}
                        onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
                    <input
                        type="password"
                        value={formData.password}
                        onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                
                <div className="flex items-center">
                    <input 
                        id="remember-me" 
                        name="remember-me" 
                        type="checkbox"
                        checked={rememberMe}
                        onChange={(e) => setRememberMe(e.target.checked)}
                        className="h-4 w-4 text-red-500 focus:ring-red-400 border-gray-300 rounded" 
                    />
                    <label htmlFor="remember-me" className="ml-2 block text-sm text-gray-700">
                        Remember me
                    </label>
                </div>
                
                <button
                    type="submit"
                    className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors"
                >
                    Login
                </button>
            </form>
            
            <div className="mt-4 space-y-3">
                <div className="text-center">
                    <button onClick={onForgotPassword} className="text-red-500 hover:text-red-600 text-sm">
                        Forgot Password?
                    </button>
                </div>
                <div className="text-center">
                    <button onClick={onMobileLogin} className="text-blue-500 hover:text-blue-600 text-sm">
                        Login with Mobile
                    </button>
                </div>
                <p className="text-center text-gray-600">
                    Don't have an account?{' '}
                    <button onClick={onSwitchToRegister} className="text-red-500 hover:text-red-600">
                        Register here
                    </button>
                </p>
            </div>
        </div>
    );
};

const RegisterForm = ({ onRegister, onSwitchToLogin }) => {
    const [formData, setFormData] = React.useState({ username: '', email: '', password: '', confirmPassword: '' });

    const handleSubmit = (e) => {
        e.preventDefault();
        if (formData.password !== formData.confirmPassword) {
            alert('Passwords do not match!');
            return;
        }
        // Log the data being sent
        console.log('RegisterForm submitting:', { 
            username: formData.username, 
            email: formData.email, 
            password: formData.password 
        });
        
        onRegister({ 
            username: formData.username, 
            email: formData.email, 
            password: formData.password 
        });
    };

    return (
        <div className="bg-white rounded-lg shadow-md p-8">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">Register</h2>
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Username</label>
                    <input
                        type="text"
                        value={formData.username}
                        onChange={(e) => setFormData({ ...formData, username: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Email</label>
                    <input
                        type="email"
                        value={formData.email}
                        onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Password</label>
                    <input
                        type="password"
                        value={formData.password}
                        onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Confirm Password</label>
                    <input
                        type="password"
                        value={formData.confirmPassword}
                        onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        required
                    />
                </div>
                <button
                    type="submit"
                    className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors"
                >
                    Register
                </button>
            </form>
            <p className="mt-4 text-center text-gray-600">
                Already have an account?{' '}
                <button onClick={onSwitchToLogin} className="text-red-500 hover:text-red-600">
                    Login here
                </button>
            </p>
        </div>
    );
};

// Request Password Reset Form
const RequestResetView = ({ onBackToLogin, onResetSent }) => {
    const [email, setEmail] = React.useState('');
    const [isLoading, setIsLoading] = React.useState(false);
    const [message, setMessage] = React.useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        setIsLoading(true);
        setMessage('');

        try {
            const response = await fetch('/request-password-reset', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email })
            });

            const data = await response.json();
            
            if (response.ok) {
                setMessage(data.message);
                setTimeout(() => onResetSent(email), 2000);
            } else {
                setMessage(data.error || 'Failed to send reset email');
            }
        } catch (error) {
            setMessage('Network error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="bg-white rounded-lg shadow-md p-8">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">Reset Password</h2>
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Email Address</label>
                    <input
                        type="email"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        placeholder="Enter your email address"
                        required
                    />
                </div>
                <button
                    type="submit"
                    disabled={isLoading}
                    className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                >
                    {isLoading ? 'Sending...' : 'Send Reset Link'}
                </button>
            </form>
            
            {message && (
                <div className={`mt-4 p-3 rounded-md text-sm ${
                    message.includes('error') ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
                }`}>
                    {message}
                </div>
            )}
            
            <div className="mt-4 text-center">
                <button onClick={onBackToLogin} className="text-red-500 hover:text-red-600">
                    Back to Login
                </button>
            </div>
        </div>
    );
};

// Set New Password Form
const SetNewPasswordView = ({ email, onPasswordReset, onBackToLogin }) => {
    const [formData, setFormData] = React.useState({ new_password: '', confirm_password: '' });
    const [isLoading, setIsLoading] = React.useState(false);
    const [message, setMessage] = React.useState('');

    const handleSubmit = async (e) => {
        e.preventDefault();
        
        if (formData.new_password !== formData.confirm_password) {
            setMessage('Passwords do not match');
            return;
        }

        if (formData.new_password.length < 6) {
            setMessage('Password must be at least 6 characters long');
            return;
        }

        setIsLoading(true);
        setMessage('');

        try {
            // Extract token from URL
            const urlParams = new URLSearchParams(window.location.search);
            const token = urlParams.get('token') || window.location.pathname.split('/').pop();
            
            const response = await fetch(`/reset-password/${token}`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ new_password: formData.new_password })
            });

            const data = await response.json();
            
            if (response.ok) {
                setMessage('Password reset successfully!');
                setTimeout(() => onPasswordReset(), 2000);
            } else {
                setMessage(data.error || 'Failed to reset password');
            }
        } catch (error) {
            setMessage('Network error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="bg-white rounded-lg shadow-md p-8">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">Set New Password</h2>
            <p className="text-center text-gray-600 mb-4">Reset password for: {email}</p>
            
            <form onSubmit={handleSubmit} className="space-y-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">New Password</label>
                    <input
                        type="password"
                        value={formData.new_password}
                        onChange={(e) => setFormData({ ...formData, new_password: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        placeholder="Enter new password"
                        required
                    />
                </div>
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Confirm Password</label>
                    <input
                        type="password"
                        value={formData.confirm_password}
                        onChange={(e) => setFormData({ ...formData, confirm_password: e.target.value })}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        placeholder="Confirm new password"
                        required
                    />
                </div>
                <button
                    type="submit"
                    disabled={isLoading}
                    className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                >
                    {isLoading ? 'Resetting...' : 'Reset Password'}
                </button>
            </form>
            
            {message && (
                <div className={`mt-4 p-3 rounded-md text-sm ${
                    message.includes('error') ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
                }`}>
                    {message}
                </div>
            )}
            
            <div className="mt-4 text-center">
                <button onClick={onBackToLogin} className="text-red-500 hover:text-red-600">
                    Back to Login
                </button>
            </div>
        </div>
    );
};

// Mobile Login Form
const MobileLoginView = ({ onBackToLogin, onLoginSuccess }) => {
    const [phoneNumber, setPhoneNumber] = React.useState('');
    const [otp, setOtp] = React.useState('');
    const [isLoading, setIsLoading] = React.useState(false);
    const [message, setMessage] = React.useState('');
    const [otpSent, setOtpSent] = React.useState(false);

    const handleSendOTP = async () => {
        if (!phoneNumber) {
            setMessage('Please enter a phone number');
            return;
        }

        setIsLoading(true);
        setMessage('');

        try {
            const response = await fetch('/send-otp', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ phone_number: phoneNumber })
            });

            const data = await response.json();
            
            if (response.ok) {
                setMessage('OTP sent successfully! Check your phone.');
                setOtpSent(true);
            } else {
                setMessage(data.error || 'Invalid OTP');
            }
        } catch (error) {
            setMessage('Network error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    const handleVerifyOTP = async (e) => {
        e.preventDefault();
        
        if (!otp) {
            setMessage('Please enter the OTP');
            return;
        }

        setIsLoading(true);
        setMessage('');

        try {
            const response = await fetch('/verify-otp', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ phone_number: phoneNumber, otp })
            });

            const data = await response.json();
            
            if (response.ok) {
                setMessage('Login successful!');
                setTimeout(() => onLoginSuccess(data.user), 1000);
            } else {
                setMessage(data.error || 'Invalid OTP');
            }
        } catch (error) {
            setMessage('Network error. Please try again.');
        } finally {
            setIsLoading(false);
        }
    };

    return (
        <div className="bg-white rounded-lg shadow-md p-8">
            <h2 className="text-2xl font-bold text-gray-800 mb-6 text-center">Mobile Login</h2>

            <div className="space-y-4">
                <div>
                    <label className="block text-sm font-medium text-gray-700 mb-1">Phone Number</label>
                    <input
                        type="tel"
                        value={phoneNumber}
                        onChange={(e) => setPhoneNumber(e.target.value)}
                        className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                        placeholder="e.g., +1234567890"
                    />
                </div>

                {otpSent && (
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">OTP Code</label>
                        <input
                            type="text"
                            value={otp}
                            onChange={(e) => setOtp(e.target.value)}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                            placeholder="Enter the 6-digit code"
                        />
                    </div>
                )}

                {!otpSent ? (
                    <button
                        onClick={handleSendOTP}
                        disabled={isLoading}
                        className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                    >
                        {isLoading ? 'Sending...' : 'Send OTP'}
                    </button>
                ) : (
                    <button
                        onClick={handleVerifyOTP}
                        disabled={isLoading}
                        className="w-full bg-red-500 text-white py-2 rounded-md hover:bg-red-600 transition-colors disabled:opacity-50"
                    >
                        {isLoading ? 'Verifying...' : 'Verify OTP'}
                    </button>
                )}

                {message && (
                    <div className={`p-3 rounded-md text-sm ${message.toLowerCase().includes('error') ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'}`}>
                        {message}
                    </div>
                )}

                <div className="text-center">
                    <button onClick={onBackToLogin} className="text-red-500 hover:text-red-600">
                        Back to Login
                    </button>
                </div>
            </div>
        </div>
    );
};



// Landing navigation data (provided structure)
const MENU_TOOLS = {
    organize: [
        { id: 'merge', name: 'Merge PDF' },
        { id: 'split', name: 'Split PDF' },
        { id: 'organize', name: 'Organize PDF' },
        { id: 'rotate', name: 'Rotate PDF' },
    ],
    optimize: [
        { id: 'compress', name: 'Compress PDF' },
        { id: 'repair', name: 'Repair PDF' },
    ],
    convert: [
        { id: 'pdf_to_word', name: 'PDF to Word' },
        { id: 'pdf_to_powerpoint', name: 'PDF to PowerPoint' },
        { id: 'pdf_to_excel', name: 'PDF to Excel' },
        { id: 'pdf_to_jpg', name: 'PDF to JPG' },
        { id: 'word_to_pdf', name: 'Word to PDF' },
        { id: 'powerpoint_to_pdf', name: 'PowerPoint to PDF' },
        { id: 'excel_to_pdf', name: 'Excel to PDF' },
        { id: 'jpg_to_pdf', name: 'JPG to PDF' },
    ],
    edit: [
        { id: 'add_page_numbers', name: 'Add Page Numbers' },
        { id: 'watermark', name: 'Add Watermark' },
        { id: 'edit_pdf', name: 'Edit PDF' },
    ],
    security: [
        { id: 'unlock', name: 'Unlock PDF' },
        { id: 'protect', name: 'Protect PDF' },
        { id: 'sign', name: 'Sign PDF' },
    ],
};

const NavDropdown = ({ title, items, onItemClick }) => {
    const [isOpen, setIsOpen] = React.useState(false);
    return (
        <div className="relative" onMouseLeave={() => setIsOpen(false)}>
            <button
                onMouseEnter={() => setIsOpen(true)}
                className="text-sm font-medium text-gray-700 hover:text-red-500 flex items-center gap-1 transition-colors"
            >
                <span>{title}</span>
                <svg width="14" height="14" viewBox="0 0 24 24" className={`transition-transform ${isOpen ? 'rotate-180' : ''}`}><path d="M6 9l6 6 6-6" stroke="currentColor" strokeWidth="2" fill="none" strokeLinecap="round" strokeLinejoin="round"/></svg>
            </button>
            {isOpen && (
                <div className="absolute top-full left-0 mt-2 w-48 bg-white border rounded-md shadow-lg p-2 z-50">
                    {items.map((item) => (
                        <a
                            key={item.id}
                            href="#"
                            onClick={(e) => { e.preventDefault(); onItemClick(item.id); }}
                            className="block px-4 py-2 text-sm text-gray-700 rounded-md hover:bg-red-50 hover:text-red-600"
                        >
                            {item.name}
                        </a>
                    ))}
                </div>
            )}
        </div>
    );
};

const FileItem = ({ file, onRemove }) => {
    return (
        <div className="flex items-center justify-between p-3 bg-gray-50 rounded-md mb-2">
            <div className="flex items-center">
                <svg xmlns="http://www.w3.org/2000/svg" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="text-red-500 mr-3">
                    <path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/>
                    <polyline points="14,2 14,8 20,8"/>
                </svg>
                <span className="text-gray-700 font-medium">{file.name}</span>
                <span className="text-gray-500 text-sm ml-2">({formatBytes(file.size)})</span>
            </div>
            <button 
                onClick={onRemove}
                className="text-gray-400 hover:text-red-500 transition-colors p-1"
            >
                <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                    <line x1="18" y1="6" x2="6" y2="18"></line>
                    <line x1="6" y1="6" x2="18" y2="18"></line>
                </svg>
            </button>
        </div>
    );
};

const ToolOptions = ({ tool, options, setOptions }) => {
    if (!tool.options || tool.options.length === 0) return null;

    return (
        <div className="mt-6 p-4 bg-gray-50 rounded-lg">
            <h3 className="text-lg font-semibold text-gray-800 mb-4">Options</h3>
            {tool.options.map((option) => (
                <div key={option.name} className="mb-4">
                    <label className="block text-sm font-medium text-gray-700 mb-2">
                        {option.label}
                    </label>
                    {option.type === 'select' ? (
                        <select
                            value={options[option.name] || ''}
                            onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        >
                            {(option.options || []).map((choice) => (
                                <option key={choice.value} value={choice.value}>
                                    {choice.label}
                                </option>
                            ))}
                        </select>
                    ) : option.type === 'multiselect' ? (
                        <div className="space-y-2">
                            {(option.options || []).map((choice) => {
                                const selected = Array.isArray(options[option.name]) && options[option.name].includes(choice.value);
                                return (
                                    <label key={choice.value} className="flex items-center space-x-2">
                                        <input
                                            type="checkbox"
                                            checked={!!selected}
                                            onChange={(e) => {
                                                setOptions(prev => {
                                                    const prevArr = Array.isArray(prev[option.name]) ? prev[option.name] : [];
                                                    const nextArr = e.target.checked
                                                        ? [...prevArr, choice.value]
                                                        : prevArr.filter(v => v !== choice.value);
                                                    return { ...prev, [option.name]: nextArr };
                                                });
                                            }}
                                        />
                                        <span>{choice.label}</span>
                                    </label>
                                );
                            })}
                        </div>
                    ) : option.type === 'password' ? (
                        <input
                            type="password"
                            value={options[option.name] || ''}
                            onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                            placeholder={option.placeholder || ''}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                    ) : option.type === 'text' ? (
                        <input
                            type="text"
                            value={options[option.name] || ''}
                            onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                            placeholder={option.placeholder || ''}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                    ) : option.type === 'number' ? (
                        <input
                            type="number"
                            value={options[option.name] || ''}
                            onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: parseFloat(e.target.value) }))}
                            placeholder={option.placeholder || ''}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                    ) : option.type === 'json' ? (
                        <textarea
                            value={options[option.name] || ''}
                            onChange={(e) => setOptions(prev => ({ ...prev, [option.name]: e.target.value }))}
                            placeholder={option.placeholder || ''}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                    ) : option.type === 'file' ? (
                        <input
                            type="file"
                            onChange={(e) => {
                                const file = e.target.files[0];
                                setOptions(prev => ({ ...prev, [option.name]: file }));
                            }}
                            accept={option.accept || ''}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-transparent"
                        />
                    ) : null}
                </div>
            ))}
        </div>
    );
};

const Dropzone = ({ onFilesAdded, tool, onSelectClick }) => {
    const [isDragging, setIsDragging] = React.useState(false);

    const handleDrag = React.useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.type === 'dragenter' || e.type === 'dragover') {
            setIsDragging(true);
        } else if (e.type === 'dragleave') {
            setIsDragging(false);
        }
    }, []);

    const handleDrop = React.useCallback((e) => {
        e.preventDefault();
        e.stopPropagation();
        setIsDragging(false);
        if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
            onFilesAdded(Array.from(e.dataTransfer.files));
            e.dataTransfer.clearData();
        }
    }, [onFilesAdded]);

    return (
        <div
            onDragEnter={handleDrag}
            onDragLeave={handleDrag}
            onDragOver={handleDrag}
            onDrop={handleDrop}
            className={`relative flex flex-col items-center justify-center p-10 border-2 border-dashed rounded-lg transition-colors duration-200 ${isDragging ? 'border-red-500 bg-red-50' : 'border-gray-300 bg-white'}`}
        >
            <div className="text-red-500 mb-4">{renderIcon(tool.icon, 48)}</div>
            <p className="text-xl font-semibold text-gray-700">
                {tool && tool.id === 'merge' ? 'Drop multiple PDFs here' : 'Drop files here'}
            </p>
            <p className="text-gray-500 mt-1">
                {tool && tool.id === 'merge' 
                    ? 'Select multiple PDF files to combine into one document' 
                    : 'PDF, Jupyter notebooks, Python, Office documents, images, etc.'}
            </p>
            <p className="text-gray-500 mt-1">or</p>
            <button onClick={onSelectClick} className="mt-4 px-6 py-2 bg-red-500 text-white font-semibold rounded-md cursor-pointer hover:bg-red-600 transition-colors">
                {tool && tool.id === 'merge' ? 'Select Multiple PDFs' : 'Select Files'}
            </button>
        </div>
    );
};

// Mount the React application
// Create a root using the new React 18 API
// Only render if we're not using the pdf-tools.js implementation
if (!window.PDFTools) {
    const rootElement = document.getElementById('root');
    if (rootElement) {
        const root = ReactDOM.createRoot(rootElement);
        root.render(React.createElement(App));
    }
}

// Conditional rendering to prevent conflict with pdf-tools.js implementation
// The pdf-tools.js implementation is the active one for compression

// Optional PropTypes (only define if available globally)
if (window && window.PropTypes) {
    const { PropTypes } = window;
    ToolOptions.propTypes = {
        tool: PropTypes.object.isRequired,
        onOptionChange: PropTypes.func.isRequired,
    };
    FileItem.propTypes = {
        file: PropTypes.object.isRequired,
        onRemove: PropTypes.func.isRequired,
    };
    ToolCard.propTypes = {
        toolId: PropTypes.string.isRequired,
        onSelect: PropTypes.func.isRequired,
    };
}

export default App;
