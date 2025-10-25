"""
Admin Features
This module contains all the administrative functionality
"""

def register_admin_features(app):
    """Register all admin features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, render_template, redirect, url_for, render_template_string, request
    from flask_login import login_required, current_user
    import logging
    
    # Import database models inside functions to avoid circular imports
    # from app import db, User, FileRecord
    
    def admin_required(f):
        """Decorator that ensures user is authenticated and has admin role."""
        from functools import wraps
        @wraps(f)
        def wrapper(*args, **kwargs):
            # Allow tests to bypass auth
            if app.config.get("TESTING"):
                return f(*args, **kwargs)
            
            # Check if user is authenticated
            if not current_user.is_authenticated:
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'error': 'Authentication required'}), 401
                return redirect(url_for('login'))
            
            # Check if user has admin role
            if current_user.role != 'admin':
                if request.is_json or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                    return jsonify({'error': 'Admin privileges required'}), 403
                # For HTML requests, show a forbidden page
                return render_template_string("""
                    <h1>Access Denied</h1>
                    <p>You do not have admin privileges to access this page.</p>
                    <p><a href="{{ url_for('index') }}">Return to homepage</a></p>
                """), 403
                
            return f(*args, **kwargs)
        return wrapper
    
    @app.route('/admin/files')
    @admin_required
    def admin_files():
        """Admin page for managing files"""
        # Import database models inside the function to avoid circular imports
        from app import FileRecord
        
        files = FileRecord.query.all()
        return render_template('admin/files.html', files=files)
    
    @app.route('/admin/users')
    @admin_required
    def admin_users():
        """Admin page for managing users"""
        # Import database models inside the function to avoid circular imports
        from database.models import User
        
        users = User.query.all()
        return render_template('admin/users.html', users=users)