from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from factoryrescue.services.firebase_service import FirebaseUser, FirebasePartRequest, FirebaseWorkshopProfile, FirebaseMatchResult
from factoryrescue.services.matching import MatchingService


requests_bp = Blueprint('requests', __name__)


@requests_bp.route('', methods=['POST'])
@jwt_required()
def create_request():
    """Create a new part request and return matching workshops"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    if not user or user.get('role') != 'factory':
        return jsonify({'error': 'Only factories can create requests'}), 403
    
    # Validate required fields
    required_fields = ['part_name', 'material', 'urgency_level']
    for field in required_fields:
        if not data.get(field):
            return jsonify({'error': f'{field} is required'}), 400
    
    if data['urgency_level'] not in ['Low', 'Medium', 'Critical']:
        return jsonify({'error': 'Urgency level must be Low, Medium, or Critical'}), 400
    
    # Create part request in Firebase
    part_request = FirebasePartRequest.create_part_request(
        factory_id=user_id,
        part_name=data['part_name'],
        material=data['material'],
        tolerance=data.get('tolerance'),
        quantity=data.get('quantity', 1),
        urgency_level=data['urgency_level'],
        description=data.get('description'),
        drawing_file_path=data.get('drawing_file_path')
    )
    
    # Generate matches immediately
    matches = MatchingService.generate_matches(part_request)
    
    return jsonify({
        'message': 'Part request created successfully. Please select a workshop.',
        'request': part_request,
        'matches': matches
    }), 201



@requests_bp.route('/<request_id>/select-workshop', methods=['POST'])
@jwt_required()
def select_workshop(request_id):
    """Factory selects a workshop for their request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    if not user or user.get('role') != 'factory':
        return jsonify({'error': 'Only factories can select workshops'}), 403
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    if part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    if part_request.get('status') != 'selecting':
        return jsonify({'error': 'Workshop already selected or request not in selection phase'}), 400
    
    workshop_id = data.get('workshop_id')
    if not workshop_id:
        return jsonify({'error': 'workshop_id is required'}), 400
    
    # Verify this workshop was matched
    matches = FirebaseMatchResult.get_matches_by_request(request_id)
    match = next((m for m in matches if m.get('workshop_id') == workshop_id), None)
    
    if not match:
        return jsonify({'error': 'Invalid workshop selection'}), 400
    
    # Update request
    FirebasePartRequest.update_part_request(request_id, {
        'selected_workshop_id': workshop_id,
        'status': 'waiting_response'
    })
    
    # Update match status
    FirebaseMatchResult.update_match_result(match['id'], {'status': 'pending'})
    
    # Get updated request
    updated_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    return jsonify({
        'message': 'Workshop selected successfully. Waiting for workshop response.',
        'request': updated_request
    }), 200


@requests_bp.route('', methods=['GET'])
@jwt_required()
def get_requests():
    """Get requests based on user role"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    status = request.args.get('status')
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    
    result = FirebasePartRequest.get_part_requests_paginated(user, page=page, per_page=per_page, status=status)
    
    return jsonify(result), 200


@requests_bp.route('/<request_id>', methods=['GET'])
@jwt_required()
def get_request(request_id):
    """Get a specific request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Check access
    if user.get('role') == 'factory' and part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    if user.get('role') == 'workshop':
        profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
        if not profile or part_request.get('selected_workshop_id') != profile.get('id'):
            return jsonify({'error': 'Access denied'}), 403
    
    # Get matches if in selecting phase
    matches = []
    if part_request.get('status') == 'selecting':
        matches = FirebaseMatchResult.get_matches_by_request(request_id)
    
    response = {
        'request': part_request,
        'matches': matches
    }
    
    return jsonify(response), 200


@requests_bp.route('/<request_id>', methods=['PUT'])
@jwt_required()
def update_request(request_id):
    """Update a part request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Only factory can update their own requests
    if user.get('role') != 'factory' or part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    # Can only update if not yet accepted
    if part_request.get('status') in ['accepted', 'completed']:
        return jsonify({'error': 'Cannot update accepted or completed requests'}), 400
    
    # Update fields
    update_data = {}
    if 'part_name' in data:
        update_data['part_name'] = data['part_name']
    if 'material' in data:
        update_data['material'] = data['material']
    if 'tolerance' in data:
        update_data['tolerance'] = data['tolerance']
    if 'quantity' in data:
        update_data['quantity'] = data['quantity']
    if 'urgency_level' in data:
        if data['urgency_level'] in ['Low', 'Medium', 'Critical']:
            update_data['urgency_level'] = data['urgency_level']
    if 'description' in data:
        update_data['description'] = data['description']
    
    updated_request = FirebasePartRequest.update_part_request(request_id, update_data)
    
    return jsonify({
        'message': 'Request updated successfully',
        'request': updated_request
    }), 200


@requests_bp.route('/<request_id>/status', methods=['PUT'])
@jwt_required()
def update_request_status(request_id):
    """Update request status"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    if not data.get('status'):
        return jsonify({'error': 'Status is required'}), 400
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Factory can update status of their own requests
    if user.get('role') == 'factory':
        if part_request.get('factory_id') != user_id:
            return jsonify({'error': 'Access denied'}), 403
    elif user.get('role') != 'admin':
        return jsonify({'error': 'Access denied'}), 403
    
    valid_statuses = ['pending', 'selecting', 'waiting_response', 'accepted', 'rejected', 'completed']
    if data['status'] not in valid_statuses:
        return jsonify({'error': 'Invalid status'}), 400
    
    updated_request = FirebasePartRequest.update_part_request(request_id, {'status': data['status']})
    
    return jsonify({
        'message': 'Status updated successfully',
        'request': updated_request
    }), 200


@requests_bp.route('/<request_id>', methods=['DELETE'])
@jwt_required()
def delete_request(request_id):
    """Delete a part request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Only factory can delete their own requests
    if user.get('role') != 'factory' or part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    FirebasePartRequest.delete_part_request(request_id)
    
    return jsonify({'message': 'Request deleted successfully'}), 200

