"""
Interface to database models for PDF Tools Application
This module provides imports for all database models to maintain compatibility
"""

# Import all models from the db module to maintain compatibility
from .db import (
    db, 
    User, 
    UserLoginHistory, 
    FileRecord, 
    FileConversionRecord, 
    ProcessedFile,
    UserSettings
)