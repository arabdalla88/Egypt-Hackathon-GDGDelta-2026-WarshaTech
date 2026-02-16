from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from factoryrescue.services.firebase_service import FirebaseUser, FirebasePartRequest, FirebaseWorkshopProfile, FirebaseMatchResult
from factoryrescue.services.matching import MatchingService


matches_bp = Blueprint('matches', __name__)


@matches_bp.route('/request/<request_id>', methods=['POST'])
@jwt_required()
def generate_matches(request_id):
    """Generate matches for a part request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Only factory or admin can generate matches
    if user.get('role') not in ['factory', 'admin']:
        return jsonify({'error': 'Access denied'}), 403
    
    if user.get('role') == 'factory' and part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    # Generate matches
    matches = MatchingService.generate_matches(part_request)
    
    return jsonify({
        'message': f'Generated {len(matches)} matches',
        'matches': matches
    }), 200


@matches_bp.route('/request/<request_id>', methods=['GET'])
@jwt_required()
def get_matches_for_request(request_id):
    """Get matches for a specific request"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    part_request = FirebasePartRequest.get_part_request_by_id(request_id)
    
    if not part_request:
        return jsonify({'error': 'Request not found'}), 404
    
    # Check access
    if user.get('role') == 'factory' and part_request.get('factory_id') != user_id:
        return jsonify({'error': 'Access denied'}), 403
    
    matches = FirebaseMatchResult.get_matches_by_request(request_id)
    
    return jsonify({
        'matches': matches
    }), 200


@matches_bp.route('/workshop/<workshop_id>', methods=['GET'])
@jwt_required()
def get_matches_for_workshop(workshop_id):
    """Get matches for a workshop"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    
    # Only workshop owner or admin can view
    if user.get('role') == 'workshop':
        profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
        if not profile or profile.get('id') != workshop_id:
            return jsonify({'error': 'Access denied'}), 403
    elif user.get('role') != 'admin':
        return jsonify({'error': 'Access denied'}), 403
    
    status = request.args.get('status')
    
    matches = FirebaseMatchResult.get_matches_by_workshop(workshop_id, status=status)
    
    return jsonify({
        'matches': matches
    }), 200


@matches_bp.route('/<match_id>/respond', methods=['POST'])
@jwt_required()
def respond_to_match(match_id):
    """Workshop responds to a match (accept/reject) with delivery time"""
    user_id = get_jwt_identity()
    user = FirebaseUser.get_user_by_id(user_id)
    data = request.get_json()
    
    match = FirebaseMatchResult.get_match_result_by_id(match_id)
    
    if not match:
        return jsonify({'error': 'Match not found'}), 404
    
    # Only the selected workshop can respond
    if user.get('role') != 'workshop':
        return jsonify({'error': 'Only workshops can respond to matches'}), 403
    
    profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
    if not profile or match.get('workshop_id') != profile.get('id'):
        return jsonify({'error': 'Access denied'}), 403
    
    action = data.get('action')
    if action not in ['accept', 'reject']:
        return jsonify({'error': 'Action must be accept or reject'}), 400
    
    part_request = FirebasePartRequest.get_part_request_by_id(match.get('part_request_id'))
    
    if part_request.get('status') != 'waiting_response':
        return jsonify({'error': 'Request is not waiting for response'}), 400
    
    if action == 'accept':
        # Workshop must provide delivery time
        delivery_time = data.get('delivery_time')
        if not delivery_time:
            return jsonify({'error': 'delivery_time is required when accepting'}), 400
        
        try:
            delivery_time = int(delivery_time)
            if delivery_time < 1:
                return jsonify({'error': 'delivery_time must be at least 1 hour'}), 400
        except ValueError:
            return jsonify({'error': 'delivery_time must be a number'}), 400
        
        # Update match
        FirebaseMatchResult.update_match_result(match_id, {
            'status': 'accepted',
            'proposed_delivery_time': delivery_time
        })
        
        # Update request status
        FirebasePartRequest.update_part_request(part_request['id'], {
            'status': 'accepted',
            'final_delivery_time': delivery_time
        })
        
        # Reject all other matches for this request
        FirebaseMatchResult.mark_others_as_rejected(part_request['id'], match_id)
        
    else:  # reject
        FirebaseMatchResult.update_match_result(match_id, {'status': 'rejected'})
        
        # Check if all workshops rejected
        pending_count = FirebaseMatchResult.get_pending_matches_count(part_request['id'])
        
        if pending_count == 0:
            FirebasePartRequest.update_part_request(part_request['id'], {'status': 'rejected'})
    
    # Get updated data
    updated_match = FirebaseMatchResult.get_match_result_by_id(match_id)
    updated_request = FirebasePartRequest.get_part_request_by_id(part_request['id'])
    
    return jsonify({
        'message': f'Match {action}ed successfully',
        'match': updated_match,
        'request': updated_request
    }), 200

