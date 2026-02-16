from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from werkzeug.security import generate_password_hash, check_password_hash
from factoryrescue.services.firebase_service import FirebaseUser, FirebaseWorkshopProfile


auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    data = request.get_json()
    
    # Validate required fields
    required_fields = ['name', 'email', 'password', 'role']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400
    
    # Validate role
    if data['role'] not in ['factory', 'workshop', 'admin']:
        return jsonify({'error': 'Role must be either factory, workshop, or admin'}), 400

    
    # Check if email already exists
    existing_user = FirebaseUser.get_user_by_email(data['email'])
    if existing_user:
        return jsonify({'error': 'Email already registered'}), 400
    
    # Create password hash
    password_hash = generate_password_hash(data['password'])
    
    # Create user
    user = FirebaseUser.create_user(
        name=data['name'],
        email=data['email'],
        password_hash=password_hash,
        role=data['role']
    )
    
    # If workshop, create empty profile
    if data['role'] == 'workshop':
        profile = FirebaseWorkshopProfile.create_workshop_profile(user['id'])
    
    return jsonify({
        'message': 'User registered successfully',
        'user': user
    }), 201


@auth_bp.route('/seed-admin', methods=['POST'])
def seed_admin():
    """Seed a default admin user if no admin exists"""
    # Check if any admin already exists
    all_users = FirebaseUser.get_all_users(role='admin')
    if all_users:
        return jsonify({'message': 'Admin user already exists', 'email': all_users[0]['email']}), 200
    
    # Create default admin
    password_hash = generate_password_hash('admin123')
    admin = FirebaseUser.create_user(
        name='System Admin',
        email='admin@factoryrescue.com',
        password_hash=password_hash,
        role='admin'
    )
    
    return jsonify({
        'message': 'Admin user created successfully',
        'email': 'admin@factoryrescue.com',
        'password': 'admin123'
    }), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """Login and get access token"""
    data = request.get_json()
    
    if not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Email and password are required'}), 400
    
    user = FirebaseUser.get_user_by_email(data['email'])
    
    if not user or not check_password_hash(user['password_hash'], data['password']):
        return jsonify({'error': 'Invalid email or password'}), 401
    
    # Create access token
    access_token = create_access_token(identity=str(user['id']))

    
    return jsonify({
        'access_token': access_token,
        'user': user
    }), 200


@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    """Get current user info"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify(user), 200


@auth_bp.route('/change-password', methods=['POST'])
@jwt_required()
def change_password():
    """Change user password"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    if not data.get('current_password') or not data.get('new_password'):
        return jsonify({'error': 'Current password and new password are required'}), 400
    
    if not check_password_hash(user['password_hash'], data['current_password']):
        return jsonify({'error': 'Current password is incorrect'}), 401
    
    # Update password
    new_password_hash = generate_password_hash(data['new_password'])
    FirebaseUser.update_user(user_id, {'password_hash': new_password_hash})
    
    return jsonify({'message': 'Password changed successfully'}), 200
