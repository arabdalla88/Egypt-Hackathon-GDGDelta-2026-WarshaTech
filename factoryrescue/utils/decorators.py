from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt_identity
from factoryrescue.models import User


def role_required(*roles):
    """Decorator to check if user has required role"""
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user_id = get_jwt_identity()
            user = User.query.get(user_id)
            
            if not user:
                return jsonify({'error': 'User not found'}), 404
            
            if user.role not in roles:
                return jsonify({'error': 'Access denied. Required role: ' + ', '.join(roles)}), 403
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator


def admin_required(f):
    """Decorator to check if user is admin"""
    return role_required('admin')(f)


def factory_required(f):
    """Decorator to check if user is a factory"""
    return role_required('factory')(f)


def workshop_required(f):
    """Decorator to check if user is a workshop"""
    return role_required('workshop')(f)
