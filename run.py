"""
Application entry point
"""
import os
import logging
from app import create_app

# Configure logging to suppress verbose output - show ONLY connection errors
logging.getLogger('werkzeug').setLevel(logging.WARNING)
logging.getLogger('flask').setLevel(logging.WARNING)
logging.getLogger('common.health_check').setLevel(logging.WARNING)
logging.getLogger('pikepdf._core').setLevel(logging.WARNING)
logging.getLogger('sqlalchemy').setLevel(logging.WARNING)

# Create application instance
app = create_app(os.environ.get('FLASK_ENV', 'development'))

if __name__ == '__main__':
    # Ensure upload directories exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(app.config['PROCESSED_FOLDER'], exist_ok=True)
    
    # Check database connection status within app context
    from common.health_check import ApplicationHealthCheck
    
    with app.app_context():
        health_check = ApplicationHealthCheck()
        db_status, db_message = health_check.check_database()
    
    # Display startup info
    print("\n" + "="*60)
    if db_status:
        print("[OK] Database Connection: SUCCESSFUL")
    else:
        print(f"[FAILED] Database Connection: FAILED - {db_message}")
    print("="*60)
    
    # Get host and port
    host = os.environ.get('FLASK_HOST', '0.0.0.0')
    port = int(os.environ.get('FLASK_PORT', 5000))
    
    # Display access URL
    if host == '0.0.0.0':
        display_host = '127.0.0.1'
    else:
        display_host = host
    
    print(f"\nApplication running at: http://{display_host}:{port}")
    print("="*60 + "\n")
    
    # Run the application
    app.run(
        host=host,
        port=port,
        debug=app.config.get('DEBUG', False)
    )