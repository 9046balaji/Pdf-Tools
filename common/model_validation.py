"""
Database Model Validation Framework
Provides reusable validation utilities for SQLAlchemy models
"""

import logging
from typing import Dict, List, Any, Optional, Type, Union
from datetime import datetime, date
import re

logger = logging.getLogger(__name__)

# Optional: email_validator for enhanced validation
# Falls back to regex if not available
try:
    from email_validator import validate_email, EmailNotValidError
    HAS_EMAIL_VALIDATOR = True
except ImportError:
    HAS_EMAIL_VALIDATOR = False
    EmailNotValidError = ValueError
    
    def validate_email(email_str: str, check_deliverability: bool = True) -> Dict[str, str]:
        """Fallback email validation using regex when email_validator is not available"""
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not re.match(email_pattern, email_str):
            raise EmailNotValidError(f"Invalid email format: {email_str}")
        return {"email": email_str}


class ValidationError(ValueError):
    """Raised when model validation fails"""
    
    def __init__(self, model_name: str, field_name: str, message: str, value: Any = None):
        self.model_name = model_name
        self.field_name = field_name
        self.message = message
        self.value = value
        super().__init__(f"{model_name}.{field_name}: {message}")


class ModelValidator:
    """Base class providing validation utilities for models"""
    
    # Define validation rules - override in subclasses
    REQUIRED_FIELDS: List[str] = []
    FIELD_TYPES: Dict[str, Type] = {}
    FIELD_CONSTRAINTS: Dict[str, Dict[str, Any]] = {}
    
    @classmethod
    def validate(cls, **kwargs) -> Dict[str, str]:
        """
        Validate field values before model creation/update.
        
        Args:
            **kwargs: Field names and values to validate
            
        Returns:
            Dictionary with field names as keys and error messages as values
            Empty dict if validation passes
        """
        errors = {}
        
        # Check required fields
        for field in cls.REQUIRED_FIELDS:
            if field not in kwargs or kwargs[field] is None:
                errors[field] = f"Required field '{field}' is missing or None"
        
        # Check field types
        for field, expected_type in cls.FIELD_TYPES.items():
            if field in kwargs and kwargs[field] is not None:
                value = kwargs[field]
                if not isinstance(value, expected_type):
                    errors[field] = f"Expected type {expected_type.__name__}, got {type(value).__name__}"
        
        # Check field constraints
        for field, constraints in cls.FIELD_CONSTRAINTS.items():
            if field in kwargs and kwargs[field] is not None:
                value = kwargs[field]
                
                # Min length constraint
                if 'min_length' in constraints:
                    if isinstance(value, str) and len(value) < constraints['min_length']:
                        errors[field] = f"Length must be at least {constraints['min_length']}"
                
                # Max length constraint
                if 'max_length' in constraints:
                    if isinstance(value, str) and len(value) > constraints['max_length']:
                        errors[field] = f"Length must be at most {constraints['max_length']}"
                
                # Min value constraint
                if 'min_value' in constraints:
                    if value < constraints['min_value']:
                        errors[field] = f"Value must be at least {constraints['min_value']}"
                
                # Max value constraint
                if 'max_value' in constraints:
                    if value > constraints['max_value']:
                        errors[field] = f"Value must be at most {constraints['max_value']}"
                
                # Pattern constraint (regex)
                if 'pattern' in constraints:
                    import re
                    if not re.match(constraints['pattern'], str(value)):
                        errors[field] = f"Value does not match pattern: {constraints['pattern']}"
                
                # Allowed values constraint
                if 'allowed_values' in constraints:
                    if value not in constraints['allowed_values']:
                        allowed = ", ".join(str(v) for v in constraints['allowed_values'])
                        errors[field] = f"Value must be one of: {allowed}"
                
                # Email validation
                if constraints.get('email', False):
                    try:
                        validate_email(value)
                    except EmailNotValidError as e:
                        errors[field] = f"Invalid email address: {str(e)}"
        
        return errors
    
    @classmethod
    def validate_or_raise(cls, model_name: str, **kwargs) -> None:
        """
        Validate fields and raise ValidationError if any issues found.
        
        Args:
            model_name: Name of the model for error messages
            **kwargs: Field names and values to validate
            
        Raises:
            ValidationError: If validation fails
        """
        errors = cls.validate(**kwargs)
        if errors:
            # Build detailed error message
            error_details = "; ".join([f"{k}: {v}" for k, v in errors.items()])
            raise ValidationError(model_name, "multi-field", error_details)
    
    def validate_instance(self) -> Dict[str, str]:
        """
        Validate the current model instance.
        
        Returns:
            Dictionary with field names as keys and error messages as values
        """
        kwargs = {}
        for field in self.REQUIRED_FIELDS + list(self.FIELD_TYPES.keys()) + list(self.FIELD_CONSTRAINTS.keys()):
            if hasattr(self, field):
                kwargs[field] = getattr(self, field)
        
        return self.__class__.validate(**kwargs)
    
    def validate_instance_or_raise(self) -> None:
        """
        Validate the current model instance and raise if errors found.
        
        Raises:
            ValidationError: If validation fails
        """
        errors = self.validate_instance()
        if errors:
            model_name = self.__class__.__name__
            error_details = "; ".join([f"{k}: {v}" for k, v in errors.items()])
            raise ValidationError(model_name, "multi-field", error_details)


# Common validation constraint presets
class CommonConstraints:
    """Common validation constraint definitions"""
    
    # Username constraints
    USERNAME = {
        'min_length': 3,
        'max_length': 100,
        'pattern': r'^[a-zA-Z0-9_.-]+$',
    }
    
    # Email constraints
    EMAIL = {
        'max_length': 255,
        'email': True,
    }
    
    # Password constraints (min 8 chars, at least one upper, one lower, one digit)
    PASSWORD = {
        'min_length': 8,
        'pattern': r'^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).+$',
    }
    
    # Token constraints
    TOKEN = {
        'min_length': 20,
        'max_length': 255,
    }
    
    # File size (in bytes)
    FILE_SIZE = {
        'min_value': 0,
        'max_value': 100 * 1024 * 1024,  # 100MB
    }
    
    # UUID pattern
    UUID = {
        'pattern': r'^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$',
    }
    
    # IP address pattern (IPv4 or IPv6)
    IP_ADDRESS = {
        'pattern': r'^(\d{1,3}\.){3}\d{1,3}$|^[0-9a-f:]+$',
    }


def validate_string(value: str, min_length: int = 0, max_length: int = None, 
                   pattern: str = None, allowed_values: List[str] = None) -> Optional[str]:
    """Validate a string value. Returns error message or None if valid."""
    if not isinstance(value, str):
        return f"Expected string, got {type(value).__name__}"
    
    if len(value) < min_length:
        return f"String length must be at least {min_length}"
    
    if max_length and len(value) > max_length:
        return f"String length must be at most {max_length}"
    
    if pattern:
        import re
        if not re.match(pattern, value):
            return f"String does not match pattern: {pattern}"
    
    if allowed_values and value not in allowed_values:
        return f"Value must be one of: {', '.join(allowed_values)}"
    
    return None


def validate_email_address(value: str) -> Optional[str]:
    """Validate email address. Returns error message or None if valid."""
    if not isinstance(value, str):
        return f"Expected string, got {type(value).__name__}"
    
    try:
        validate_email(value)
        return None
    except EmailNotValidError as e:
        return str(e)


def validate_number(value: Union[int, float], min_value: float = None, 
                   max_value: float = None, allowed_values: List = None) -> Optional[str]:
    """Validate a number. Returns error message or None if valid."""
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        return f"Expected number, got {type(value).__name__}"
    
    if min_value is not None and value < min_value:
        return f"Value must be at least {min_value}"
    
    if max_value is not None and value > max_value:
        return f"Value must be at most {max_value}"
    
    if allowed_values and value not in allowed_values:
        return f"Value must be one of: {', '.join(str(v) for v in allowed_values)}"
    
    return None


def validate_date(value: date) -> Optional[str]:
    """Validate a date. Returns error message or None if valid."""
    if not isinstance(value, (date, datetime)):
        return f"Expected date or datetime, got {type(value).__name__}"
    
    return None


def validate_datetime(value: datetime) -> Optional[str]:
    """Validate a datetime. Returns error message or None if valid."""
    if not isinstance(value, datetime):
        return f"Expected datetime, got {type(value).__name__}"
    
    return None


__all__ = [
    'ValidationError',
    'ModelValidator',
    'CommonConstraints',
    'validate_string',
    'validate_email_address',
    'validate_number',
    'validate_date',
    'validate_datetime',
]
