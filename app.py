import os
from flask import Flask, jsonify, send_from_directory
from flask_cors import CORS
from config import config
from factoryrescue.extensions import jwt



def create_app(config_name='default'):
    """Application factory pattern"""
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Enable CORS for all domains on all routes
    CORS(app, resources={r"/api/*": {"origins": "*"}}, supports_credentials=True)
    
    # Initialize JWT only (no SQLAlchemy)
    jwt.init_app(app)
    
    # Create upload folder if not exists
    upload_folder = app.config.get('UPLOAD_FOLDER')
    if upload_folder and not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    
    # Register blueprints
    from factoryrescue.routes.auth import auth_bp
    from factoryrescue.routes.users import users_bp
    from factoryrescue.routes.workshops import workshops_bp
    from factoryrescue.routes.requests import requests_bp
    from factoryrescue.routes.matches import matches_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(users_bp, url_prefix='/api/users')
    app.register_blueprint(workshops_bp, url_prefix='/api/workshops')
    app.register_blueprint(requests_bp, url_prefix='/api/requests')
    app.register_blueprint(matches_bp, url_prefix='/api/matches')
    
    # Seed admin user on startup
    with app.app_context():
        seed_admin_user()
    
    @app.route('/api/health')
    def health_check():
        return {'status': 'healthy', 'service': 'FactoryRescue API', 'database': 'Firebase'}
    
    # Serve frontend static files
    @app.route('/')
    def serve_index():
        return send_from_directory('.', 'index.html')
    
    @app.route('/<path:path>')
    def serve_static(path):
        if os.path.exists(path):
            return send_from_directory('.', path)
        # For SPA routing, return index.html for unknown paths
        return send_from_directory('.', 'index.html')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found(error):
        return jsonify({'error': 'Not found'}), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({'error': 'Internal server error'}), 500
    
    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({'error': 'Bad request'}), 400
    
    return app


def seed_admin_user():
    """Seed a default admin user if no admin exists"""
    from factoryrescue.services.firebase_service import FirebaseUser
    from werkzeug.security import generate_password_hash
    
    # Check if any admin already exists
    all_users = FirebaseUser.get_all_users(role='admin')
    if all_users:
        return
    
    # Create default admin
    password_hash = generate_password_hash('admin123')
    admin = FirebaseUser.create_user(
        name='System Admin',
        email='admin@factoryrescue.com',
        password_hash=password_hash,
        role='admin'
    )
    
    if admin:
        print("✅ Admin user created successfully!")
        print("   Email: admin@factoryrescue.com")
        print("   Password: admin123")
    else:
        print("⚠️  Failed to create admin user (may already exist)")


app = create_app(os.environ.get('FLASK_CONFIG', 'default'))

if __name__ == '__main__':
    # ده هيفضل شغال لو جربت تشغله لوكال
    port = int(os.environ.get('PORT', 8080))
    app.run(host='0.0.0.0', port=port, debug=True)

