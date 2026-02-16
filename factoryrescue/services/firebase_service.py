import os
import uuid
from datetime import datetime
from firebase_config import (
    get_firebase_credentials,
    FIREBASE_PROJECT_ID,
    COLLECTION_USERS,
    COLLECTION_WORKSHOP_PROFILES,
    COLLECTION_PART_REQUESTS,
    COLLECTION_MATCH_RESULTS
)

# Firebase imports
import firebase_admin
from firebase_admin import credentials, firestore

# Global Firestore client
_firestore_client = None

def get_firestore_client():
    """Initialize and return Firestore client"""
    global _firestore_client
    
    if _firestore_client is None:
        # Check if Firebase app is already initialized
        if not firebase_admin._apps:
            cred = credentials.Certificate(get_firebase_credentials())
            firebase_admin.initialize_app(cred, {
                'projectId': FIREBASE_PROJECT_ID
            })
        
        _firestore_client = firestore.client()
    
    return _firestore_client


def generate_id():
    """Generate a unique ID"""
    return str(uuid.uuid4())


# ==================== USER OPERATIONS ====================

class FirebaseUser:
    """Firebase user model and operations"""
    
    @staticmethod
    def create_user(name, email, password_hash, role):
        """Create a new user"""
        db = get_firestore_client()
        
        # Check if email already exists
        existing = FirebaseUser.get_user_by_email(email)
        if existing:
            return None
        
        user_data = {
            'name': name,
            'email': email,
            'password_hash': password_hash,
            'role': role,
            'created_at': datetime.utcnow().isoformat()
        }
        
        doc_ref = db.collection(COLLECTION_USERS).document()
        doc_ref.set(user_data)
        
        user_data['id'] = doc_ref.id
        return user_data
    
    @staticmethod
    def get_user_by_id(user_id):
        """Get user by ID"""
        db = get_firestore_client()
        doc = db.collection(COLLECTION_USERS).document(user_id).get()
        
        if doc.exists:
            user_data = doc.to_dict()
            user_data['id'] = doc.id
            return user_data
        return None
    
    @staticmethod
    def get_user_by_email(email):
        """Get user by email"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_USERS).where('email', '==', email).limit(1).get()
        
        for doc in docs:
            user_data = doc.to_dict()
            user_data['id'] = doc.id
            return user_data
        return None
    
    @staticmethod
    def get_all_users(role=None):
        """Get all users, optionally filtered by role"""
        db = get_firestore_client()
        collection = db.collection(COLLECTION_USERS)
        
        if role:
            docs = collection.where('role', '==', role).get()
        else:
            docs = collection.get()
        
        users = []
        for doc in docs:
            user_data = doc.to_dict()
            user_data['id'] = doc.id
            users.append(user_data)
        
        # Sort by created_at descending
        users.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return users
    
    @staticmethod
    def get_users_paginated(role=None, page=1, per_page=20):
        """Get users with pagination"""
        all_users = FirebaseUser.get_all_users(role)
        
        start = (page - 1) * per_page
        end = start + per_page
        
        return {
            'users': all_users[start:end],
            'total': len(all_users),
            'page': page,
            'per_page': per_page,
            'pages': (len(all_users) + per_page - 1) // per_page
        }
    
    @staticmethod
    def update_user(user_id, data):
        """Update user"""
        db = get_firestore_client()
        
        # Remove 'id' from data if present
        data.pop('id', None)
        
        db.collection(COLLECTION_USERS).document(user_id).update(data)
        
        return FirebaseUser.get_user_by_id(user_id)
    
    @staticmethod
    def delete_user(user_id):
        """Delete user"""
        db = get_firestore_client()
        db.collection(COLLECTION_USERS).document(user_id).delete()
    
    @staticmethod
    def count_users(role=None):
        """Count users"""
        return len(FirebaseUser.get_all_users(role))


# ==================== WORKSHOP PROFILE OPERATIONS ====================

class FirebaseWorkshopProfile:
    """Firebase workshop profile model and operations"""
    
    @staticmethod
    def create_workshop_profile(user_id):
        """Create a new workshop profile"""
        db = get_firestore_client()
        
        profile_data = {
            'user_id': user_id,
            'machines_available': '',
            'max_precision': '',
            'supported_materials': '',
            'reliability_score': 0.0,
            'avg_delivery_time': 0,
            'past_jobs_count': 0,
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        
        doc_ref = db.collection(COLLECTION_WORKSHOP_PROFILES).document()
        doc_ref.set(profile_data)
        
        profile_data['id'] = doc_ref.id
        return profile_data
    
    @staticmethod
    def get_workshop_profile_by_id(profile_id):
        """Get workshop profile by ID"""
        db = get_firestore_client()
        doc = db.collection(COLLECTION_WORKSHOP_PROFILES).document(profile_id).get()
        
        if doc.exists:
            profile_data = doc.to_dict()
            profile_data['id'] = doc.id
            return profile_data
        return None
    
    @staticmethod
    def get_workshop_profile_by_user_id(user_id):
        """Get workshop profile by user ID"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_WORKSHOP_PROFILES).where('user_id', '==', user_id).limit(1).get()
        
        for doc in docs:
            profile_data = doc.to_dict()
            profile_data['id'] = doc.id
            return profile_data
        return None
    
    @staticmethod
    def get_all_workshops(min_reliability=0):
        """Get all workshops, optionally filtered by minimum reliability"""
        db = get_firestore_client()
        
        # Get all users with role 'workshop'
        users = FirebaseUser.get_all_users(role='workshop')
        user_ids = [u['id'] for u in users]
        
        workshops = []
        for user_id in user_ids:
            profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user_id)
            if profile:
                # Include user info
                user = FirebaseUser.get_user_by_id(user_id)
                profile['user'] = user
                
                # Filter by reliability
                if profile.get('reliability_score', 0) >= min_reliability:
                    workshops.append(profile)
        
        # Sort by reliability_score descending
        workshops.sort(key=lambda x: x.get('reliability_score', 0), reverse=True)
        
        return workshops
    
    @staticmethod
    def get_workshops_paginated(page=1, per_page=20, min_reliability=0):
        """Get workshops with pagination"""
        all_workshops = FirebaseWorkshopProfile.get_all_workshops(min_reliability)
        
        start = (page - 1) * per_page
        end = start + per_page
        
        return {
            'workshops': all_workshops[start:end],
            'total': len(all_workshops),
            'page': page,
            'per_page': per_page,
            'pages': (len(all_workshops) + per_page - 1) // per_page
        }
    
    @staticmethod
    def update_workshop_profile(profile_id, data):
        """Update workshop profile"""
        db = get_firestore_client()
        
        # Remove 'id' from data if present
        data.pop('id', None)
        
        data['updated_at'] = datetime.utcnow().isoformat()
        
        db.collection(COLLECTION_WORKSHOP_PROFILES).document(profile_id).update(data)
        
        return FirebaseWorkshopProfile.get_workshop_profile_by_id(profile_id)
    
    @staticmethod
    def search_workshops(material='', machine=''):
        """Search workshops by material or machine"""
        all_workshops = FirebaseWorkshopProfile.get_all_workshops()
        
        results = []
        for workshop in all_workshops:
            machines = workshop.get('machines_available', '').lower()
            materials = workshop.get('supported_materials', '').lower()
            
            match = True
            if material and material.lower() not in materials:
                match = False
            if machine and machine.lower() not in machines:
                match = False
            
            if match:
                results.append(workshop)
        
        return results


# ==================== PART REQUEST OPERATIONS ====================

class FirebasePartRequest:
    """Firebase part request model and operations"""
    
    @staticmethod
    def create_part_request(factory_id, part_name, material, tolerance, quantity, urgency_level, description, drawing_file_path):
        """Create a new part request"""
        db = get_firestore_client()
        
        request_data = {
            'factory_id': factory_id,
            'part_name': part_name,
            'material': material,
            'tolerance': tolerance or '',
            'quantity': quantity,
            'urgency_level': urgency_level,
            'description': description or '',
            'drawing_file_path': drawing_file_path or '',
            'status': 'selecting',
            'selected_workshop_id': None,
            'final_delivery_time': None,
            'created_at': datetime.utcnow().isoformat(),
            'updated_at': datetime.utcnow().isoformat()
        }
        
        doc_ref = db.collection(COLLECTION_PART_REQUESTS).document()
        doc_ref.set(request_data)
        
        request_data['id'] = doc_ref.id
        return request_data
    
    @staticmethod
    def get_part_request_by_id(request_id):
        """Get part request by ID"""
        db = get_firestore_client()
        doc = db.collection(COLLECTION_PART_REQUESTS).document(request_id).get()
        
        if doc.exists:
            request_data = doc.to_dict()
            request_data['id'] = doc.id
            
            # Get factory info
            if request_data.get('factory_id'):
                factory = FirebaseUser.get_user_by_id(request_data['factory_id'])
                request_data['factory_name'] = factory.get('name') if factory else None
            
            # Get selected workshop info
            if request_data.get('selected_workshop_id'):
                workshop = FirebaseWorkshopProfile.get_workshop_profile_by_id(request_data['selected_workshop_id'])
                if workshop and workshop.get('user_id'):
                    workshop_user = FirebaseUser.get_user_by_id(workshop['user_id'])
                    request_data['selected_workshop_name'] = workshop_user.get('name') if workshop_user else None
            
            return request_data
        return None
    
    @staticmethod
    def get_part_requests_by_factory(factory_id, status=None):
        """Get part requests by factory ID"""
        db = get_firestore_client()
        
        if status:
            docs = db.collection(COLLECTION_PART_REQUESTS).where('factory_id', '==', factory_id).where('status', '==', status).get()
        else:
            docs = db.collection(COLLECTION_PART_REQUESTS).where('factory_id', '==', factory_id).get()
        
        requests = []
        for doc in docs:
            request_data = doc.to_dict()
            request_data['id'] = doc.id
            requests.append(request_data)
        
        # Sort by created_at descending
        requests.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return requests
    
    @staticmethod
    def get_part_requests_by_workshop(workshop_profile_id, status=None):
        """Get part requests by workshop ID (selected workshop)"""
        db = get_firestore_client()
        
        if status:
            docs = db.collection(COLLECTION_PART_REQUESTS).where('selected_workshop_id', '==', workshop_profile_id).where('status', '==', status).get()
        else:
            docs = db.collection(COLLECTION_PART_REQUESTS).where('selected_workshop_id', '==', workshop_profile_id).get()
        
        requests = []
        for doc in docs:
            request_data = doc.to_dict()
            request_data['id'] = doc.id
            requests.append(request_data)
        
        # Sort by created_at descending
        requests.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return requests
    
    @staticmethod
    def get_all_part_requests(status=None):
        """Get all part requests"""
        db = get_firestore_client()
        
        if status:
            docs = db.collection(COLLECTION_PART_REQUESTS).where('status', '==', status).get()
        else:
            docs = db.collection(COLLECTION_PART_REQUESTS).get()
        
        requests = []
        for doc in docs:
            request_data = doc.to_dict()
            request_data['id'] = doc.id
            requests.append(request_data)
        
        # Sort by created_at descending
        requests.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return requests
    
    @staticmethod
    def get_part_requests_paginated(user, page=1, per_page=20, status=None):
        """Get part requests with pagination based on user role"""
        if user.get('role') == 'factory':
            requests = FirebasePartRequest.get_part_requests_by_factory(user['id'], status)
        elif user.get('role') == 'workshop':
            profile = FirebaseWorkshopProfile.get_workshop_profile_by_user_id(user['id'])
            if profile:
                requests = FirebasePartRequest.get_part_requests_by_workshop(profile['id'], status)
            else:
                requests = []
        else:  # admin
            requests = FirebasePartRequest.get_all_part_requests(status)
        
        # Add factory names
        for req in requests:
            if req.get('factory_id'):
                factory = FirebaseUser.get_user_by_id(req['factory_id'])
                req['factory_name'] = factory.get('name') if factory else None
        
        start = (page - 1) * per_page
        end = start + per_page
        
        return {
            'requests': requests[start:end],
            'total': len(requests),
            'page': page,
            'per_page': per_page,
            'pages': (len(requests) + per_page - 1) // per_page
        }
    
    @staticmethod
    def update_part_request(request_id, data):
        """Update part request"""
        db = get_firestore_client()
        
        # Remove 'id' from data if present
        data.pop('id', None)
        
        data['updated_at'] = datetime.utcnow().isoformat()
        
        db.collection(COLLECTION_PART_REQUESTS).document(request_id).update(data)
        
        return FirebasePartRequest.get_part_request_by_id(request_id)
    
    @staticmethod
    def delete_part_request(request_id):
        """Delete part request"""
        db = get_firestore_client()
        
        # Delete associated matches
        FirebaseMatchResult.delete_matches_by_request(request_id)
        
        db.collection(COLLECTION_PART_REQUESTS).document(request_id).delete()
    
    @staticmethod
    def count_part_requests(status=None):
        """Count part requests"""
        return len(FirebasePartRequest.get_all_part_requests(status))


# ==================== MATCH RESULT OPERATIONS ====================

class FirebaseMatchResult:
    """Firebase match result model and operations"""
    
    @staticmethod
    def create_match_result(part_request_id, workshop_id, compatibility_score, precision_score, 
                           material_score, reliability_score, urgency_score, estimated_price, 
                           estimated_delivery_time, recommended, status):
        """Create a new match result"""
        db = get_firestore_client()
        
        match_data = {
            'part_request_id': part_request_id,
            'workshop_id': workshop_id,
            'compatibility_score': compatibility_score,
            'precision_score': precision_score,
            'material_score': material_score,
            'reliability_score': reliability_score,
            'urgency_score': urgency_score,
            'estimated_price': estimated_price,
            'estimated_delivery_time': estimated_delivery_time,
            'recommended': recommended,
            'status': status,
            'proposed_delivery_time': None,
            'created_at': datetime.utcnow().isoformat()
        }
        
        doc_ref = db.collection(COLLECTION_MATCH_RESULTS).document()
        doc_ref.set(match_data)
        
        match_data['id'] = doc_ref.id
        return match_data
    
    @staticmethod
    def get_match_result_by_id(match_id):
        """Get match result by ID"""
        db = get_firestore_client()
        doc = db.collection(COLLECTION_MATCH_RESULTS).document(match_id).get()
        
        if doc.exists:
            match_data = doc.to_dict()
            match_data['id'] = doc.id
            
            # Get workshop name
            if match_data.get('workshop_id'):
                workshop = FirebaseWorkshopProfile.get_workshop_profile_by_id(match_data['workshop_id'])
                if workshop and workshop.get('user_id'):
                    workshop_user = FirebaseUser.get_user_by_id(workshop['user_id'])
                    match_data['workshop_name'] = workshop_user.get('name') if workshop_user else None
            
            return match_data
        return None
    
    @staticmethod
    def get_matches_by_request(part_request_id):
        """Get match results by part request ID"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_MATCH_RESULTS).where('part_request_id', '==', part_request_id).get()
        
        matches = []
        for doc in docs:
            match_data = doc.to_dict()
            match_data['id'] = doc.id
            
            # Get workshop name
            if match_data.get('workshop_id'):
                workshop = FirebaseWorkshopProfile.get_workshop_profile_by_id(match_data['workshop_id'])
                if workshop and workshop.get('user_id'):
                    workshop_user = FirebaseUser.get_user_by_id(workshop['user_id'])
                    match_data['workshop_name'] = workshop_user.get('name') if workshop_user else None
            
            matches.append(match_data)
        
        # Sort by compatibility_score descending
        matches.sort(key=lambda x: x.get('compatibility_score', 0), reverse=True)
        
        return matches
    
    @staticmethod
    def get_matches_by_workshop(workshop_id, status=None):
        """Get match results by workshop ID"""
        db = get_firestore_client()
        
        if status:
            docs = db.collection(COLLECTION_MATCH_RESULTS).where('workshop_id', '==', workshop_id).where('status', '==', status).get()
        else:
            docs = db.collection(COLLECTION_MATCH_RESULTS).where('workshop_id', '==', workshop_id).get()
        
        matches = []
        for doc in docs:
            match_data = doc.to_dict()
            match_data['id'] = doc.id
            matches.append(match_data)
        
        # Sort by created_at descending
        matches.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return matches
    
    @staticmethod
    def get_match_by_request_and_workshop(part_request_id, workshop_id):
        """Get match result by part request and workshop"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_MATCH_RESULTS).where('part_request_id', '==', part_request_id).where('workshop_id', '==', workshop_id).limit(1).get()
        
        for doc in docs:
            match_data = doc.to_dict()
            match_data['id'] = doc.id
            return match_data
        return None
    
    @staticmethod
    def update_match_result(match_id, data):
        """Update match result"""
        db = get_firestore_client()
        
        # Remove 'id' from data if present
        data.pop('id', None)
        
        db.collection(COLLECTION_MATCH_RESULTS).document(match_id).update(data)
        
        return FirebaseMatchResult.get_match_result_by_id(match_id)
    
    @staticmethod
    def delete_matches_by_request(part_request_id):
        """Delete all match results for a part request"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_MATCH_RESULTS).where('part_request_id', '==', part_request_id).get()
        
        for doc in docs:
            doc.reference.delete()
    
    @staticmethod
    def mark_others_as_rejected(part_request_id, exclude_match_id):
        """Mark all other matches as rejected for a part request"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_MATCH_RESULTS).where('part_request_id', '==', part_request_id).get()
        
        for doc in docs:
            if doc.id != exclude_match_id:
                doc.reference.update({'status': 'rejected'})
    
    @staticmethod
    def get_pending_matches_count(part_request_id):
        """Get count of pending matches for a part request"""
        db = get_firestore_client()
        docs = db.collection(COLLECTION_MATCH_RESULTS).where('part_request_id', '==', part_request_id).where('status', '==', 'pending').get()
        
        return len(list(docs))
