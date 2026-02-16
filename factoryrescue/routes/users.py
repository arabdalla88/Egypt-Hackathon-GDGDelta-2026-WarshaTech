from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from factoryrescue.services.firebase_service import FirebaseUser, FirebasePartRequest


users_bp = Blueprint('users', __name__)


@users_bp.route('', methods=['GET'])
@jwt_required()
def get_users():
    """Get all users (admin only)"""
    user_id = get_jwt_identity()
    current_user = FirebaseUser.get_user_by_id(user_id)

    
    if not current_user or current_user.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    role = request.args.get('role')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = FirebaseUser.get_users_paginated(role=role, page=page, per_page=per_page)
    
    return jsonify(result), 200


@users_bp.route('/<user_id>', methods=['GET'])
@jwt_required()
def get_user(user_id):
    """Get user by ID"""
    user = FirebaseUser.get_user_by_id(user_id)
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    return jsonify(user), 200


@users_bp.route('/<user_id>', methods=['PUT'])
@jwt_required()
def update_user(user_id):
    """Update user (admin only)"""
    user_id_current = get_jwt_identity()
    current_user = FirebaseUser.get_user_by_id(user_id_current)
    
    if not current_user or current_user.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    user = FirebaseUser.get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    data = request.get_json()
    
    # Update allowed fields
    update_data = {}
    if 'name' in data:
        update_data['name'] = data['name']
    if 'email' in data:
        # Check if email already exists for another user
        existing = FirebaseUser.get_user_by_email(data['email'])
        if existing and existing['id'] != user_id:
            return jsonify({'error': 'Email already in use'}), 400
        update_data['email'] = data['email']
    if 'role' in data and data['role'] in ['factory', 'workshop', 'admin']:
        update_data['role'] = data['role']
    
    updated_user = FirebaseUser.update_user(user_id, update_data)
    
    return jsonify({
        'message': 'User updated successfully',
        'user': updated_user
    }), 200


@users_bp.route('/<user_id>', methods=['DELETE'])
@jwt_required()
def delete_user(user_id):
    """Delete user (admin only)"""
    user_id_current = get_jwt_identity()
    current_user = FirebaseUser.get_user_by_id(user_id_current)

    
    if not current_user or current_user.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    user = FirebaseUser.get_user_by_id(user_id)
    if not user:
        return jsonify({'error': 'User not found'}), 404
    
    FirebaseUser.delete_user(user_id)
    
    return jsonify({'message': 'User deleted successfully'}), 200


@users_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    """Get user statistics (admin only)"""
    user_id = get_jwt_identity()
    current_user = FirebaseUser.get_user_by_id(user_id)

    
    if not current_user or current_user.get('role') != 'admin':
        return jsonify({'error': 'Admin access required'}), 403
    
    total_users = FirebaseUser.count_users()
    factories = FirebaseUser.count_users(role='factory')
    workshops = FirebaseUser.count_users(role='workshop')
    total_requests = FirebasePartRequest.count_part_requests()
    pending_requests = FirebasePartRequest.count_part_requests(status='pending')
    
    return jsonify({
        'total_users': total_users,
        'factories': factories,
        'workshops': workshops,
        'total_requests': total_requests,
        'pending_requests': pending_requests
    }), 200
