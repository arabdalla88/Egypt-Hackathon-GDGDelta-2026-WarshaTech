import os
import json

# Firebase configuration
FIREBASE_CONFIG_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), 
    'hackathon-26-dbc5e-firebase-adminsdk-fbsvc-0b3b54b70a.json'
)

def get_firebase_credentials():
    """Load Firebase credentials from the JSON file"""
    try:
        with open(FIREBASE_CONFIG_PATH, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise FileNotFoundError(f"Firebase credentials file not found at {FIREBASE_CONFIG_PATH}")

# Firebase project ID
FIREBASE_PROJECT_ID = 'hackathon-26-dbc5e'

# Firebase collections (table names in Firestore)
COLLECTION_USERS = 'users'
COLLECTION_WORKSHOP_PROFILES = 'workshop_profiles'
COLLECTION_PART_REQUESTS = 'part_requests'
COLLECTION_MATCH_RESULTS = 'match_results'
