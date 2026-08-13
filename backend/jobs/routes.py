from flask import Blueprint, request, jsonify, g
from extensions import get_db, limiter
from bson import ObjectId
from auth.middleware import token_required, admin_required
from datetime import datetime, timezone

jobs_bp = Blueprint('jobs', __name__)

# --- Admin Routes ---

@jobs_bp.route('/admin', methods=['POST'])
@token_required
@admin_required
@limiter.limit("20 per minute")
def create_job():
    try:
        data = request.get_json() or {}
        
        # Validations
        title = data.get('title', '').strip()
        description = data.get('description', '').strip()
        technologies = data.get('technologies', [])
        experience_level = data.get('experience_level', 'Any')
        custom_questions = data.get('custom_questions', [])
        
        if not title or not description:
            return jsonify({'message': 'Title and description are required'}), 400
            
        db = get_db()
        
        job = {
            'title': title,
            'description': description,
            'technologies': technologies,
            'experience_level': experience_level,
            'custom_questions': custom_questions,
            'is_active': True,
            'created_by': ObjectId(g.user['_id']),
            'created_at': datetime.now(timezone.utc)
        }
        
        result = db.jobs.insert_one(job)
        job['_id'] = str(result.inserted_id)
        job['created_by'] = str(job['created_by'])
        
        return jsonify({'message': 'Job created successfully', 'job': job}), 201
        
    except Exception as e:
        print(f"Error creating job: {str(e)}")
        return jsonify({'message': 'Failed to create job'}), 500

@jobs_bp.route('/admin', methods=['GET'])
@token_required
@admin_required
def get_admin_jobs():
    try:
        db = get_db()
        jobs = list(db.jobs.find().sort('created_at', -1))
        
        for j in jobs:
            j['_id'] = str(j['_id'])
            j['created_by'] = str(j['created_by'])
            # Count applicants via tests collection
            j['applicant_count'] = db.tests.count_documents({'job_id': ObjectId(j['_id']), 'is_practice': {'$ne': True}})
            
        return jsonify({'jobs': jobs}), 200
    except Exception as e:
        print(f"Error retrieving admin jobs: {str(e)}")
        return jsonify({'message': 'Failed to retrieve jobs'}), 500

@jobs_bp.route('/admin/<job_id>', methods=['PUT'])
@token_required
@admin_required
def update_job(job_id):
    try:
        data = request.get_json() or {}
        update_fields = {}
        
        if 'title' in data: update_fields['title'] = data['title'].strip()
        if 'description' in data: update_fields['description'] = data['description'].strip()
        if 'technologies' in data: update_fields['technologies'] = data['technologies']
        if 'experience_level' in data: update_fields['experience_level'] = data['experience_level']
        if 'custom_questions' in data: update_fields['custom_questions'] = data['custom_questions']
        if 'is_active' in data: update_fields['is_active'] = bool(data['is_active'])
            
        db = get_db()
        result = db.jobs.update_one({'_id': ObjectId(job_id)}, {'$set': update_fields})
        
        if result.matched_count == 0:
            return jsonify({'message': 'Job not found'}), 404
            
        return jsonify({'message': 'Job updated successfully'}), 200
    except Exception as e:
        print(f"Error updating job: {str(e)}")
        return jsonify({'message': 'Failed to update job'}), 500

@jobs_bp.route('/admin/<job_id>', methods=['DELETE'])
@token_required
@admin_required
def delete_job(job_id):
    try:
        db = get_db()
        result = db.jobs.delete_one({'_id': ObjectId(job_id)})
        
        if result.deleted_count == 0:
            return jsonify({'message': 'Job not found'}), 404
            
        return jsonify({'message': 'Job deleted successfully'}), 200
    except Exception as e:
        print(f"Error deleting job: {str(e)}")
        return jsonify({'message': 'Failed to delete job'}), 500

# --- Candidate/Public Routes ---

@jobs_bp.route('/active', methods=['GET'])
@token_required
def get_active_jobs():
    """Returns active jobs for candidates to browse."""
    try:
        db = get_db()
        jobs = list(db.jobs.find({'is_active': True}).sort('created_at', -1))
        
        for j in jobs:
            j['_id'] = str(j['_id'])
            j['created_by'] = str(j['created_by'])
            
        return jsonify({'jobs': jobs}), 200
    except Exception as e:
        print(f"Error retrieving active jobs: {str(e)}")
        return jsonify({'message': 'Failed to retrieve active jobs'}), 500

@jobs_bp.route('/<job_id>', methods=['GET'])
@token_required
def get_job_details(job_id):
    try:
        db = get_db()
        job = db.jobs.find_one({'_id': ObjectId(job_id)})
        
        if not job:
            return jsonify({'message': 'Job not found'}), 404
            
        job['_id'] = str(job['_id'])
        job['created_by'] = str(job['created_by'])
        
        return jsonify({'job': job}), 200
    except Exception as e:
        print(f"Error retrieving job details: {str(e)}")
        return jsonify({'message': 'Failed to retrieve job details'}), 500
