from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from factoryrescue.services.firebase_service import FirebaseUser, FirebaseWorkshopProfile


workshops_bp = Blueprint('workshops', __name__)


@workshops_bp.route('', methods=['GET'])
def get_workshops():
    """Get all workshops"""
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    min_reliability = request.args.get('min_reliability', 0, type=float)
    
    result = FirebaseWorkshopProfile.get_workshops_paginated(
        page=page, 
        per_page=per_page, 
        min_reliability=min_reliability
    )
    
    return jsonify(result), 200


@workshops_bp.route('/<workshop_id>', methods=['GET'])
def get_workshop(workshop_id):
    """Get workshop by ID"""
    workshop = FirebaseWorkshopProfile.get_workshop_profile_by_id(workshop_id)
    
    if not workshop:
        return jsonify({'error': 'Workshop not found'}), 404
    
    return jsonify(workshop), 200


@workshops_bp.route('/profile', methods=['GET'])
@jwt_required()
def get_my_profile():
    """Get current user's workshop profile"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    if not user or user.get('role') != 'workshop':
        return jsonify({'error': 'Workshop profile not found'}), 404
    
    profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
    
    if not profile:
        # Create empty profile if doesn't exist
        profile = FirebaseWorkshopProfile.create_workshop_profile(user_id)
    
    return jsonify(profile), 200


@workshops_bp.route('/profile', methods=['PUT'])
@jwt_required()
def update_profile():
    """Update workshop profile"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    if not user or user.get('role') != 'workshop':
        return jsonify({'error': 'Workshop profile not found'}), 404
    
    profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
    
    if not profile:
        # Create profile first
        profile = FirebaseWorkshopProfile.create_workshop_profile(user_id)
    
    # Update fields
    update_data = {}
    
    if 'machines_available' in data:
        if isinstance(data['machines_available'], list):
            update_data['machines_available'] = ','.join(data['machines_available'])
        else:
            update_data['machines_available'] = data['machines_available']
    
    if 'max_precision' in data:
        update_data['max_precision'] = data['max_precision']
    
    if 'supported_materials' in data:
        if isinstance(data['supported_materials'], list):
            update_data['supported_materials'] = ','.join(data['supported_materials'])
        else:
            update_data['supported_materials'] = data['supported_materials']
    
    if 'reliability_score' in data:
        update_data['reliability_score'] = data['reliability_score']
    
    if 'avg_delivery_time' in data:
        update_data['avg_delivery_time'] = data['avg_delivery_time']
    
    if 'past_jobs_count' in data:
        update_data['past_jobs_count'] = data['past_jobs_count']
    
    updated_profile = FirebaseWorkshopProfile.update_workshop_profile(profile['id'], update_data)
    
    return jsonify({
        'message': 'Profile updated successfully',
        'profile': updated_profile
    }), 200


@workshops_bp.route('/search', methods=['GET'])
def search_workshops():
    """Search workshops by material or machine"""
    material = request.args.get('material', '')
    machine = request.args.get('machine', '')
    
    results = FirebaseWorkshopProfile.search_workshops(material=material, machine=machine)
    
    return jsonify({
        'workshops': results,
        'count': len(results)
    }), 200

