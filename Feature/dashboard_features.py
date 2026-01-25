"""
Dashboard Features
This module contains all the dashboard and UI-related functionality
"""

def register_dashboard_features(app):
    """Register all dashboard features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import send_file, render_template, jsonify, send_from_directory
    from flask_login import login_required, current_user
    from app import db
    import os
    
    @app.route('/')
    def index():
        """Main index page"""
        return render_template('index.html')
    
    # Add route for app.bundle.js and other frontend bundles
    @app.route('/app.bundle.js')
    def app_bundle():
        return send_from_directory(os.path.join(app.root_path, 'static/dist'), 'app.bundle.js')

    @app.route('/enhancedPDFTools.bundle.js')
    def enhanced_pdf_tools_bundle():
        return send_from_directory(os.path.join(app.root_path, 'static/dist'), 'enhancedPDFTools.bundle.js')

    @app.route('/enhancedSearchComponent.bundle.js')
    def enhanced_search_component_bundle():
        return send_from_directory(os.path.join(app.root_path, 'static/dist'), 'enhancedSearchComponent.bundle.js')


    # Add a route to serve login static files from templates directory
    @app.route('/static/login/<path:filename>')
    def login_static(filename):
        # Split the path to handle subdirectories correctly
        subdirs = filename.split('/')
        if len(subdirs) > 1:
            # For nested paths like 'img/login-bg.png'
            subdir, file = '/'.join(subdirs[:-1]), subdirs[-1]
            return send_from_directory(os.path.join(app.root_path, 'templates/login', subdir), file)
        else:
            # For files directly in the login directory
            return send_from_directory(os.path.join(app.root_path, 'templates/login'), filename)

    # Add a route to serve JS files from static/js directory
    @app.route('/js/<path:filename>')
    def js_files(filename):
        return send_from_directory(os.path.join(app.root_path, 'static/js'), filename)

    # Add route for CSS files
    @app.route('/css/<path:filename>')
    def css_files(filename):
        return send_from_directory(os.path.join(app.root_path, 'static/css'), filename)

    # Add route for favicon
    @app.route('/favicon.ico')
    def favicon():
        return send_from_directory(os.path.join(app.root_path, 'static'), 'favicon.ico')
    
    @app.route('/dashboard')
    @login_required
    def dashboard():
        """Main dashboard page"""
        try:
            # Import database models inside the function to avoid circular imports
            from database.models import FileRecord
            from flask_login import current_user
            
            # Get user's files
            user_files = FileRecord.query.filter_by(user_id=current_user.id).order_by(
                FileRecord.upload_time.desc()
            ).all()
            
            return render_template('dashboard.html', user_files=user_files)
        except (FileNotFoundError, AttributeError) as e:
            # Specific error handling for missing data
            import logging
            logging.error(f"Error in dashboard - data retrieval failed: {str(e)}", exc_info=True)
            return render_template('dashboard.html', user_files=[])
        except Exception as e:
            # Catch-all for unexpected errors
            import logging
            logging.error(f"Unexpected error in dashboard: {str(e)}", exc_info=True)
            return render_template('dashboard.html', user_files=[])

    @app.route('/pdf-dashboard')
    @login_required
    def pdf_dashboard():
        """PDF operations dashboard"""
        try:
            # Import database models inside the function to avoid circular imports
            from database.models import FileRecord
            from flask_login import current_user
            
            # Get user's files
            user_files = FileRecord.query.filter_by(user_id=current_user.id).order_by(
                FileRecord.upload_time.desc()
            ).all()
            
            return render_template('pdf_dashboard.html', user_files=user_files)
        except (FileNotFoundError, AttributeError) as e:
            # Specific error handling for missing data
            import logging
            logging.error(f"Error in pdf_dashboard - data retrieval failed: {str(e)}", exc_info=True)
            return render_template('pdf_dashboard.html', user_files=[])
        except Exception as e:
            # Catch-all for unexpected errors
            import logging
            logging.error(f"Unexpected error in pdf_dashboard: {str(e)}", exc_info=True)
            return render_template('pdf_dashboard.html', user_files=[])

    @app.route('/tools')
    def tools():
        """Tools page"""
        return render_template('tools.html')
    
    # Add routes for specific tools to support SPA routing
    @app.route('/tools/merge')
    @app.route('/tools/split')
    @app.route('/tools/compress')
    def tools_specific():
        """Handle specific tool routes for SPA"""
        return render_template('tools.html')
    
    @app.route('/api/dashboard/stats')
    @login_required
    def dashboard_stats():
        """Get dashboard statistics for the current user"""
        from database.models import FileRecord, ProcessedFile, FileConversionRecord
        from sqlalchemy import func
        
        try:
            user_id = current_user.id
            
            # Count uploaded files
            uploaded_count = FileRecord.query.filter_by(
                user_id=user_id, 
                is_deleted=False
            ).count()
            
            # Count processed files
            processed_count = ProcessedFile.query.filter_by(
                user_id=user_id,
                is_deleted=False
            ).count()
            
            # Calculate total storage used (uploaded files)
            uploaded_size = db.session.query(
                func.coalesce(func.sum(FileRecord.file_size), 0)
            ).filter(
                FileRecord.user_id == user_id,
                FileRecord.is_deleted == False
            ).scalar() or 0
            
            # Calculate total storage used (processed files)
            processed_size = db.session.query(
                func.coalesce(func.sum(ProcessedFile.file_size), 0)
            ).filter(
                ProcessedFile.user_id == user_id,
                ProcessedFile.is_deleted == False
            ).scalar() or 0
            
            total_storage = uploaded_size + processed_size
            
            # Get recent operations (last 5)
            recent_processed = ProcessedFile.query.filter_by(
                user_id=user_id,
                is_deleted=False
            ).order_by(ProcessedFile.created_at.desc()).limit(5).all()
            
            recent_activity = []
            for pf in recent_processed:
                recent_activity.append({
                    'id': pf.id,
                    'filename': pf.filename,
                    'operation': pf.processing_type or 'processed',
                    'created_at': pf.created_at.isoformat() if pf.created_at else None,
                    'file_size': pf.file_size
                })
            
            # Get operation breakdown
            operation_counts = db.session.query(
                ProcessedFile.processing_type,
                func.count(ProcessedFile.id)
            ).filter(
                ProcessedFile.user_id == user_id,
                ProcessedFile.is_deleted == False
            ).group_by(ProcessedFile.processing_type).all()
            
            operations_breakdown = {op_type or 'other': count for op_type, count in operation_counts}
            
            return jsonify({
                'success': True,
                'stats': {
                    'uploaded_files': uploaded_count,
                    'processed_files': processed_count,
                    'total_storage_bytes': total_storage,
                    'uploaded_storage_bytes': uploaded_size,
                    'processed_storage_bytes': processed_size,
                    'operations_breakdown': operations_breakdown,
                    'recent_activity': recent_activity
                }
            }), 200
            
        except Exception as e:
            import logging
            logging.error(f"Error fetching dashboard stats: {e}", exc_info=True)
            return jsonify({
                'success': False,
                'error': 'Failed to fetch dashboard statistics'
            }), 500
    
    @app.route('/test-route')
    def test_route():
        """Test route to verify Feature modules are working"""
        return jsonify({'message': 'Test route is working'}), 200
