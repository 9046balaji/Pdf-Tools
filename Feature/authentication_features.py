"""
Authentication Features
This module contains all the authentication-related functionality
"""

def register_authentication_features(app):
    """Register all authentication features with the Flask app"""
    
    # Import dependencies inside the function to avoid circular imports
    from flask import jsonify, request, render_template, url_for, redirect, current_app
    from flask_login import login_user, login_required, logout_user, current_user
    from werkzeug.security import generate_password_hash, check_password_hash
    from itsdangerous import URLSafeTimedSerializer, SignatureExpired, BadSignature
    import logging
    import re
    from datetime import datetime, timezone
    
    # Import error handling
    from .error_handling import ValidationError, AuthenticationError, NotFoundError
    from .error_middleware import with_error_handling
    
    # Setup logger
    logger = logging.getLogger(__name__)
    
    @app.route('/register', methods=['GET', 'POST'])
    @with_error_handling("user_registration")
    def register():
        # Import database models inside the function to avoid circular imports
        from app import db, serializer
        from database.models import User
        
        if request.method == 'GET':
            if current_user.is_authenticated:
                return redirect(url_for('dashboard'))
            return render_template('login/register.html')
        
        # POST method - handle registration
        try:
            data = request.get_json() if request.is_json else request.form
            
            # Enforce lowercase username
            username = data.get('username', '').strip().lower()
            email = data.get('email', '').strip().lower()
            password = data.get('password', '')
            confirm_password = data.get('confirm_password', '')
            
            # Validation
            if not username or not email or not password:
                raise ValidationError(
                    "All fields are required",
                    details={"missing_fields": [field for field in ["username", "email", "password"] if not data.get(field)]}
                )
            
            if len(username) < 3:
                raise ValidationError(
                    "Username must be at least 3 characters long",
                    field="username"
                )
            
            if not re.match(r'^[a-zA-Z0-9_]+$', username):
                raise ValidationError(
                    "Username can only contain letters, numbers, and underscores",
                    field="username"
                )
            
            if not re.match(r'^[^@]+@[^@]+\.[^@]+$', email):
                raise ValidationError(
                    "Invalid email format",
                    field="email"
                )
            
            if len(password) < 6:
                raise ValidationError(
                    "Password must be at least 6 characters long",
                    field="password"
                )
            
            if password != confirm_password:
                raise ValidationError(
                    "Passwords do not match",
                    field="confirm_password"
                )
            
            # Check if user already exists
            existing_user = User.query.filter_by(username=username).first()
            if existing_user:
                raise ValidationError(
                    "Username already exists",
                    field="username"
                )
            
            existing_email = User.query.filter_by(email=email).first()
            if existing_email:
                raise ValidationError(
                    "Email already registered",
                    field="email"
                )
            
            # Create new user
            hashed_password = generate_password_hash(password)
            new_user = User(
                username=username,
                email=email,
                password_hash=hashed_password
            )
            
            db.session.add(new_user)
            db.session.commit()
            
            # Log the user in
            login_user(new_user)
            
            # Return success response
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': 'Registration successful',
                    'redirect': url_for('dashboard')
                })
            else:
                return redirect(url_for('dashboard'))
                
        except ValidationError:
            # Re-raise validation errors
            raise
        except Exception as e:
            db.session.rollback()
            logging.error(f"Registration error: {e}")
            raise AuthenticationError(
                f"Registration failed: {str(e)}"
            ) from e
    
    @app.route('/login', methods=['GET', 'POST'])
    @with_error_handling("user_login")
    def login():
        # Import database models inside the function to avoid circular imports
        from app import db
        from database.models import User
        from werkzeug.security import check_password_hash
        
        if request.method == 'GET':
            if current_user.is_authenticated:
                return redirect(url_for('dashboard'))
            return render_template('login/index.html')
        
        # POST method - handle login
        try:
            data = request.get_json() if request.is_json else request.form
            
            # Enforce lowercase username
            username = data.get('username', '').strip().lower()
            password = data.get('password', '')
            remember = data.get('remember', False)
            
            # Validation
            if not username or not password:
                raise ValidationError(
                    "Username and password are required",
                    details={"missing_fields": [field for field in ["username", "password"] if not data.get(field)]}
                )
            
            # Find user
            user = User.query.filter_by(username=username).first()
            if not user or not check_password_hash(user.password_hash, password):
                raise AuthenticationError(
                    "Invalid username or password",
                    details={"username": username}
                )
            
            # Log the user in
            login_user(user, remember=remember)
            
            # Update last login info
            user.last_login = datetime.now(timezone.utc)
            user.login_count = user.login_count + 1 if user.login_count else 1
            user.last_ip = request.remote_addr
            user.user_agent = request.user_agent.string if request.user_agent else None
            
            db.session.commit()
            
            # Return success response
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': 'Login successful',
                    'redirect': url_for('dashboard')
                })
            else:
                return redirect(url_for('dashboard'))
                
        except ValidationError:
            # Re-raise validation errors
            raise
        except AuthenticationError:
            # Re-raise authentication errors
            raise
        except Exception as e:
            db.session.rollback()
            logging.error(f"Login error: {e}")
            raise AuthenticationError(
                f"Login failed: {str(e)}"
            ) from e
    
    @app.route('/logout', methods=['POST', 'GET'])
    @with_error_handling("user_logout")
    def logout():
        from flask_login import current_user
        if not current_user.is_authenticated:
            if request.is_json or request.headers.get('Accept', '').startswith('application/json'):
                return jsonify({'error': 'Not authenticated'}), 401
            return redirect(url_for('index'))
        
        logout_user()
        
        if request.is_json or request.headers.get('Accept', '').startswith('application/json'):
            return jsonify({'success': True, 'message': 'Logged out successfully'})
        return redirect(url_for('index'))
    
    @app.route('/reset-password', methods=['GET', 'POST'])
    @with_error_handling("password_reset_request")
    def reset_password_request():
        # Import database models and serializer inside the function to avoid circular imports
        from database.models import User
        from app import serializer
        
        if request.method == 'GET':
            return render_template('login/reset.html')
        
        # POST method - handle password reset request
        try:
            data = request.get_json() if request.is_json else request.form
            email = data.get('email', '').strip().lower()
            
            if not email:
                raise ValidationError("Email is required", field="email")
            
            user = User.query.filter_by(email=email).first()
            if user:
                # Generate reset token
                token = serializer.dumps(user.email, salt='password-reset-salt')
                
                # In a real application, you would send an email here
                # For now, we'll just log the token
                logging.info(f"Password reset token for {email}: {token}")
                
                # Return success response
                if request.is_json:
                    return jsonify({
                        'success': True,
                        'message': 'Password reset instructions sent to your email'
                    })
                else:
                    # For HTML form, redirect to a success page or show message
                    return render_template('login/reset.html', message='Password reset instructions sent to your email')
            else:
                # Don't reveal if email exists or not for security
                if request.is_json:
                    return jsonify({
                        'success': True,
                        'message': 'Password reset instructions sent to your email'
                    })
                else:
                    return render_template('login/reset.html', message='Password reset instructions sent to your email')
                    
        except ValidationError:
            # Re-raise validation errors
            raise
        except Exception as e:
            logging.error(f"Password reset request error: {e}")
            raise AuthenticationError(
                f"Password reset request failed: {str(e)}"
            ) from e
    
    @app.route('/reset-password/<token>', methods=['GET', 'POST'])
    @with_error_handling("password_reset")
    def reset_password(token):
        # Import database models and serializer inside the function to avoid circular imports
        from database.models import User
        from app import serializer
        
        if request.method == 'GET':
            try:
                email = serializer.loads(token, salt='password-reset-salt', max_age=3600)
            except Exception:
                return render_template('login/reset.html', error='Invalid or expired token')
            
            return render_template('login/reset.html', token=token, email=email)
        
        # POST method - handle password reset
        try:
            data = request.get_json() if request.is_json else request.form
            new_password = data.get('new_password', '')
            confirm_password = data.get('confirm_password', '')
            
            if not new_password:
                raise ValidationError("New password is required", field="new_password")
            
            if len(new_password) < 6:
                raise ValidationError(
                    "Password must be at least 6 characters long",
                    field="new_password"
                )
            
            if new_password != confirm_password:
                raise ValidationError(
                    "Passwords do not match",
                    field="confirm_password"
                )
            
            try:
                email = serializer.loads(token, salt='password-reset-salt', max_age=3600)
            except Exception:
                raise AuthenticationError("Invalid or expired token")
            
            user = User.query.filter_by(email=email).first()
            if not user:
                raise NotFoundError("User not found", resource_type="user", resource_id=email)
            
            # Update password
            user.password_hash = generate_password_hash(new_password)
            from app import db
            db.session.commit()
            
            if request.is_json:
                return jsonify({
                    'success': True,
                    'message': 'Password reset successfully'
                })
            else:
                return render_template('login/reset.html', message='Password reset successfully')
                
        except ValidationError:
            # Re-raise validation errors
            raise
        except AuthenticationError:
            # Re-raise authentication errors
            raise
        except NotFoundError:
            # Re-raise not found errors
            raise
        except Exception as e:
            logging.error(f"Password reset error: {e}")
            raise AuthenticationError(
                f"Password reset failed: {str(e)}"
            ) from e

    @app.route('/api/auth/status', methods=['GET'])
    def api_auth_status():
        """API endpoint to check authentication status - always returns 200"""
        from flask_login import current_user
        if current_user.is_authenticated:
            logger.info(f"Auth status check: User {current_user.id} authenticated")
            return jsonify({
                'authenticated': True,
                'user': {
                    'id': current_user.id,
                    'username': current_user.username,
                    'email': current_user.email
                }
            }), 200
        else:
            logger.debug("Auth status check: User not authenticated")
            return jsonify({
                'authenticated': False,
                'user': None
            }), 200

    @app.route('/api/auth/me', methods=['GET'])
    def api_auth_me():
        """API endpoint to get current user info"""
        from flask_login import current_user
        if not current_user.is_authenticated:
            return jsonify({
                'error': 'Unauthorized',
                'error_code': 'UNAUTHORIZED',
                'status_code': 401
            }), 401
        return jsonify({
            'id': current_user.id,
            'username': current_user.username,
            'email': current_user.email,
            'is_admin': current_user.is_admin
        })
