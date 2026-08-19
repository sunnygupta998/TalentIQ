import os
from flask import Flask, jsonify
from flask_cors import CORS
from extensions import socketio, limiter, init_db, get_db
import config
from constants import DEFAULT_SETTINGS

# Import blueprints
from auth.routes import auth_bp
from resume.routes import resume_bp
from test.routes import test_bp
from admin.routes import admin_bp
from interview.routes import interview_bp
from jobs.routes import jobs_bp
# We will import socket events here later
import interview.events

def create_app():
    app = Flask(__name__)
    
    # Enable Cross-Origin Resource Sharing (CORS)
    frontend_url = os.getenv('FRONTEND_URL', '*')
    if frontend_url == '*':
        CORS(app)
        socketio.init_app(app, cors_allowed_origins="*")
    else:
        allowed_origins = [frontend_url, "http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"]
        CORS(app, origins=allowed_origins)
        socketio.init_app(app, cors_allowed_origins=allowed_origins)
    limiter.init_app(app)
    
    # Load configuration
    app.config['GROQ_API_KEY'] = config.GROQ_API_KEY
    app.config['GEMINI_API_KEY'] = config.GEMINI_API_KEY
    app.config['MONGODB_URI'] = config.MONGODB_URI
    app.config['DB_NAME'] = config.DB_NAME
    app.config['JWT_SECRET'] = config.JWT_SECRET
    app.config['ADMIN_SECRET_KEY'] = config.ADMIN_SECRET_KEY
    app.config['PORT'] = config.FLASK_PORT
    
    # Initialize shared MongoDB connection
    init_db(app)
    
    # Register blueprints
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(resume_bp, url_prefix='/api/resume')
    app.register_blueprint(test_bp, url_prefix='/api/test')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(interview_bp, url_prefix='/api/interview')
    app.register_blueprint(jobs_bp, url_prefix='/api/jobs')
    
    # Ensure uploads directory exists
    uploads_dir = os.path.join(app.root_path, 'uploads')
    os.makedirs(uploads_dir, exist_ok=True)
    
    # Seed default settings
    try:
        db = get_db()
        settings_col = db.settings
        
        if settings_col.count_documents({}) == 0:
            settings_col.insert_one(dict(DEFAULT_SETTINGS))
            print("Successfully seeded default settings.")
    except Exception as e:
        print(f"Error seeding default settings: {str(e)}")
        
    # Health Check
    @app.route('/api/health', methods=['GET'])
    @app.route('/', methods=['GET'])
    def health_check():
        return jsonify({'status': 'ok', 'service': 'talentiq-backend'}), 200

    # Error Handlers
    @app.errorhandler(404)
    def page_not_found(e):
        return jsonify({'message': 'Resource not found'}), 404

    @app.errorhandler(500)
    def internal_server_error(e):
        return jsonify({'message': 'An internal server error occurred'}), 500

    @app.errorhandler(429)
    def ratelimit_handler(e):
        return jsonify({'message': 'Too many requests. Please slow down and try again later.'}), 429
        
    return app

app = create_app()

if __name__ == '__main__':
    port = int(os.environ.get("FLASK_PORT", 5000))
    print(f"Starting SocketIO server on port {port}...")
    socketio.run(app, host='0.0.0.0', port=port, debug=True, allow_unsafe_werkzeug=True)

