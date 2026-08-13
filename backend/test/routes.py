from flask import Blueprint, request, jsonify, current_app, g
from extensions import get_db
from bson import ObjectId
from datetime import datetime, timedelta, timezone
from auth.middleware import token_required
from test.generator import generate_questions
from test.grader import grade_test
from constants import DEFAULT_SETTINGS

test_bp = Blueprint('test', __name__)


def _build_synthetic_skills(job):
    """Builds a synthetic skills_analysis dict from job data (no resume available)."""
    job_technologies = job.get('technologies', [])
    experience_level = job.get('experience_level', 'Any')

    exp_years_map = {'Junior': 1, 'Mid-Level': 4, 'Senior': 7, 'Any': 3}
    exp_years = exp_years_map.get(experience_level, 3)

    return {
        'domain': job.get('title', 'Software Development'),
        'experience_years': exp_years,
        'skills': [{'name': tech, 'proficiency': 'intermediate'} for tech in job_technologies],
        'suggested_topics': job_technologies
    }


@test_bp.route('/generate/<resume_id>', methods=['POST'])
@token_required
def create_test(resume_id):
    try:
        db = get_db()
        
        # Check if resume exists and belongs to user
        resume = db.resumes.find_one({'_id': ObjectId(resume_id)})
        if not resume:
            return jsonify({'message': 'Resume not found'}), 404
            
        if g.user['role'] != 'admin' and str(resume['user_id']) != g.user['_id']:
            return jsonify({'message': 'Unauthorized to use this resume'}), 403
            
        # Check if candidate already has a test for this resume (One attempt only)
        existing_test = db.tests.find_one({
            'user_id': ObjectId(g.user['_id']),
            'resume_id': ObjectId(resume_id)
        })
        if existing_test:
            # If test is completed, candidate cannot retake
            if existing_test.get('status') == 'completed':
                return jsonify({
                    'message': 'You have already taken the test for this resume. Retakes are not allowed.',
                    'test_id': str(existing_test['_id']),
                    'status': 'completed'
                }), 400
            else:
                # If pending or in progress, return the existing test_id
                return jsonify({
                    'message': 'Test already exists for this resume',
                    'test_id': str(existing_test['_id']),
                    'status': existing_test.get('status')
                }), 200
        
        # Get settings (or default)
        settings = db.settings.find_one()
        if not settings:
            settings = dict(DEFAULT_SETTINGS)
            
        # Get job context if provided
        data = request.get_json() or {}
        job_id = data.get('job_id')
        job_context = None
        
        if job_id:
            job = db.jobs.find_one({'_id': ObjectId(job_id)})
            if job:
                job_context = job

        # Generate MCQs using AI
        questions = generate_questions(resume['skills_analysis'], settings, job_context)
        
        test_doc = {
            'user_id': ObjectId(g.user['_id']),
            'resume_id': ObjectId(resume_id),
            'job_id': ObjectId(job_id) if job_id else None,
            'questions': questions,
            'time_limit_minutes': settings.get('time_limit_minutes', 30),
            'pass_percentage': settings.get('pass_percentage', 60),
            'status': 'pending',
            'created_at': datetime.now(timezone.utc)
        }
        
        result = db.tests.insert_one(test_doc)
        test_id = str(result.inserted_id)
        
        return jsonify({
            'message': 'Test generated successfully',
            'test_id': test_id,
            'question_count': len(questions),
            'time_limit_minutes': test_doc['time_limit_minutes']
        }), 201
        
    except Exception as e:
        print(f"Error in create_test: {str(e)}")
        return jsonify({'message': 'An internal error occurred while generating the test.'}), 500

@test_bp.route('/generate-for-job/<job_id>', methods=['POST'])
@token_required
def create_test_for_job(job_id):
    try:
        db = get_db()
        
        # Verify job exists and is active
        job = db.jobs.find_one({'_id': ObjectId(job_id)})
        if not job:
            return jsonify({'message': 'Job not found'}), 404
        if not job.get('is_active', True):
            return jsonify({'message': 'This job posting is no longer active'}), 400
            
        # Check if candidate already has a test for this job (one attempt only)
        existing_test = db.tests.find_one({
            'user_id': ObjectId(g.user['_id']),
            'job_id': ObjectId(job_id),
            'resume_id': None
        })
        if existing_test:
            if existing_test.get('status') == 'completed':
                return jsonify({
                    'message': 'You have already taken the assessment for this job. Retakes are not allowed.',
                    'test_id': str(existing_test['_id']),
                    'status': 'completed'
                }), 400
            else:
                return jsonify({
                    'message': 'Assessment already exists for this job',
                    'test_id': str(existing_test['_id']),
                    'status': existing_test.get('status')
                }), 200
        
        # Get settings
        settings = db.settings.find_one()
        if not settings:
            settings = dict(DEFAULT_SETTINGS)
            
        # Build synthetic skills_analysis from job data
        synthetic_skills = _build_synthetic_skills(job)
        
        # Generate MCQs using AI with job as primary context
        questions = generate_questions(synthetic_skills, settings, job)
        
        test_doc = {
            'user_id': ObjectId(g.user['_id']),
            'resume_id': None,
            'job_id': ObjectId(job_id),
            'questions': questions,
            'time_limit_minutes': settings.get('time_limit_minutes', 30),
            'pass_percentage': settings.get('pass_percentage', 60),
            'status': 'pending',
            'created_at': datetime.now(timezone.utc)
        }
        
        result = db.tests.insert_one(test_doc)
        test_id = str(result.inserted_id)
        
        return jsonify({
            'message': 'Assessment generated successfully based on job requirements',
            'test_id': test_id,
            'question_count': len(questions),
            'time_limit_minutes': test_doc['time_limit_minutes']
        }), 201
        
    except Exception as e:
        print(f"Error in create_test_for_job: {str(e)}")
        return jsonify({'message': 'An internal error occurred while generating the assessment.'}), 500

@test_bp.route('/generate-for-job/<job_id>/practice', methods=['POST'])
@token_required
def create_practice_test_for_job(job_id):
    """Generates a practice test for a job — unlimited attempts, hidden from admin."""
    try:
        db = get_db()

        # Check if practice interviews are enabled
        settings = db.settings.find_one() or {}
        if not settings.get('enable_practice_interview', True):
            return jsonify({'message': 'Practice mode is currently disabled by the admin'}), 403

        # Verify job exists and is active
        job = db.jobs.find_one({'_id': ObjectId(job_id)})
        if not job:
            return jsonify({'message': 'Job not found'}), 404

        # Build synthetic skills_analysis from job data
        synthetic_skills = _build_synthetic_skills(job)

        # Generate MCQs (no deduplication — unlimited practice)
        questions = generate_questions(synthetic_skills, settings, job)

        test_doc = {
            'user_id': ObjectId(g.user['_id']),
            'resume_id': None,
            'job_id': ObjectId(job_id),
            'questions': questions,
            'time_limit_minutes': settings.get('time_limit_minutes', 30),
            'pass_percentage': settings.get('pass_percentage', 60),
            'status': 'pending',
            'is_practice': True,
            'created_at': datetime.now(timezone.utc)
        }

        result = db.tests.insert_one(test_doc)
        test_id = str(result.inserted_id)

        return jsonify({
            'message': 'Practice assessment generated',
            'test_id': test_id,
            'question_count': len(questions),
            'time_limit_minutes': test_doc['time_limit_minutes']
        }), 201

    except Exception as e:
        print(f"Error in create_practice_test_for_job: {str(e)}")
        return jsonify({'message': 'An internal error occurred while generating the practice assessment.'}), 500

@test_bp.route('/start/<test_id>', methods=['POST'])
@token_required
def start_test(test_id):
    try:
        db = get_db()
        
        test = db.tests.find_one({'_id': ObjectId(test_id)})
        if not test:
            return jsonify({'message': 'Test not found'}), 404
            
        if g.user['role'] != 'admin' and str(test['user_id']) != g.user['_id']:
            return jsonify({'message': 'Unauthorized to take this test'}), 403
            
        if test.get('status') == 'completed':
            return jsonify({'message': 'This test has already been completed.'}), 400
            
        # Update test status and start time if not already in progress
        update_data = {}
        if test.get('status') == 'pending':
            update_data = {
                'status': 'in_progress',
                'started_at': datetime.now(timezone.utc)
            }
            db.tests.update_one({'_id': ObjectId(test_id)}, {'$set': update_data})
            started_at = update_data['started_at']
        else:
            started_at = test.get('started_at')
            
        # Sanitize questions (Remove correct_answer and explanation to prevent cheating)
        sanitized_questions = []
        for q in test.get('questions', []):
            sanitized_q = {
                'id': q.get('id'),
                'question': q.get('question'),
                'options': q.get('options'),
                'difficulty': q.get('difficulty'),
                'skill_category': q.get('skill_category')
            }
            sanitized_questions.append(sanitized_q)
            
        return jsonify({
            'test_id': test_id,
            'questions': sanitized_questions,
            'time_limit_minutes': test.get('time_limit_minutes', 30),
            'started_at': started_at.isoformat() if started_at else None
        }), 200
        
    except Exception as e:
        print(f"Error in start_test: {str(e)}")
        return jsonify({'message': 'An internal error occurred while starting the test.'}), 500

@test_bp.route('/submit/<test_id>', methods=['POST'])
@token_required
def submit_test(test_id):
    try:
        db = get_db()
        
        test = db.tests.find_one({'_id': ObjectId(test_id)})
        if not test:
            return jsonify({'message': 'Test not found'}), 404
            
        if g.user['role'] != 'admin' and str(test['user_id']) != g.user['_id']:
            return jsonify({'message': 'Unauthorized to submit this test'}), 403
            
        if test.get('status') == 'completed':
            return jsonify({'message': 'This test has already been submitted.'}), 400
            
        # Read candidate answers and proctoring from request body
        # Expected format: { "answers": { "1": "A", "2": "C", ... }, "proctoring": { "tab_switches": 2 } }
        data = request.get_json() or {}
        submitted_answers = data.get('answers', {})
        proctoring_data = data.get('proctoring', {'tab_switches': 0})
        
        # Check if time expired (allow 2-minute buffer)
        started_at = test.get('started_at')
        if started_at:
            time_limit = timedelta(minutes=test.get('time_limit_minutes', 30))
            buffer = timedelta(minutes=2)
            if datetime.now(timezone.utc) > (started_at.replace(tzinfo=timezone.utc) + time_limit + buffer):
                # Optionally auto-submit or log warning, let's process anyway but mark it
                print("Submission received after time limit expired.")
                
        # Grade the test or bypass if cheating detected
        if proctoring_data.get('cheating_detected'):
            grading = {
                'score': 0,
                'total': len(test.get('questions', [])),
                'percentage': 0,
                'passed': False,
                'topic_breakdown': {},
                'details': "Terminated automatically due to strict violation of proctoring rules (switched tabs too many times)."
            }
            print(f"Test {test_id} terminated due to cheating.")
        else:
            grading = grade_test(
                questions=test.get('questions', []),
                submitted_answers=submitted_answers,
                pass_percentage=test.get('pass_percentage', 60)
            )
        
        # Save results to DB
        result_doc = {
            'test_id': ObjectId(test_id),
            'user_id': ObjectId(g.user['_id']),
            'answers': submitted_answers,
            'proctoring': proctoring_data,
            'score': grading['score'],
            'total': grading['total'],
            'percentage': grading['percentage'],
            'passed': grading['passed'],
            'topic_breakdown': grading['topic_breakdown'],
            'details': grading['details'],
            'submitted_at': datetime.now(timezone.utc)
        }
        
        result_insert = db.results.insert_one(result_doc)
        result_id = str(result_insert.inserted_id)
        
        # Update test document
        db.tests.update_one(
            {'_id': ObjectId(test_id)},
            {'$set': {
                'status': 'completed',
                'completed_at': datetime.now(timezone.utc),
                'result_id': ObjectId(result_id)
            }}
        )
        
        return jsonify({
            'message': 'Test submitted and graded successfully',
            'result_id': result_id,
            'score': grading['score'],
            'total': grading['total'],
            'percentage': grading['percentage'],
            'passed': grading['passed']
        }), 200
        
    except Exception as e:
        print(f"Error in submit_test: {str(e)}")
        return jsonify({'message': 'An internal error occurred while submitting the test.'}), 500

@test_bp.route('/results/<test_id>', methods=['GET'])
@token_required
def get_test_results(test_id):
    try:
        db = get_db()
        
        test = db.tests.find_one({'_id': ObjectId(test_id)})
        if not test:
            return jsonify({'message': 'Test not found'}), 404
            
        if g.user['role'] != 'admin' and str(test['user_id']) != g.user['_id']:
            return jsonify({'message': 'Unauthorized to view this test result'}), 403
            
        result = db.results.find_one({'test_id': ObjectId(test_id)})
        if not result:
            return jsonify({'message': 'Results not found for this test'}), 404
            
        # Convert IDs to strings
        result['_id'] = str(result['_id'])
        result['test_id'] = str(result['test_id'])
        result['user_id'] = str(result['user_id'])
        result['submitted_at'] = result['submitted_at'].isoformat()
        
        # Get associated interview decision if it exists
        interview = db.interviews.find_one({'test_id': ObjectId(test_id)})
        if interview:
            result['interview_decision'] = interview.get('decision', 'Pending')
            result['interview_score'] = interview.get('score', 0)
            result['interview_technical_score'] = interview.get('technical_score', 0)
            result['interview_communication_score'] = interview.get('communication_score', 0)
            result['interview_confidence_score'] = interview.get('confidence_score', 0)
            result['interview_strengths'] = interview.get('strengths', [])
            result['interview_weaknesses'] = interview.get('weaknesses', [])
            result['interview_feedback'] = interview.get('feedback', '')
            result['interview_proctoring'] = interview.get('proctoring', {'tab_switches': 0})
        else:
            result['interview_decision'] = 'Not Started'
            result['interview_score'] = 0
            result['interview_technical_score'] = 0
            result['interview_communication_score'] = 0
            result['interview_confidence_score'] = 0
            result['interview_strengths'] = []
            result['interview_weaknesses'] = []
            result['interview_feedback'] = ''
            result['interview_proctoring'] = {'tab_switches': 0}
        
        # Also append basic test info
        result['time_limit_minutes'] = test.get('time_limit_minutes')
        result['pass_percentage'] = test.get('pass_percentage')
        
        return jsonify({'results': result}), 200
        
    except Exception as e:
        print(f"Error in get_test_results: {str(e)}")
        return jsonify({'message': 'An internal error occurred while retrieving results.'}), 500

@test_bp.route('/my-tests', methods=['GET'])
@token_required
def my_tests():
    try:
        db = get_db()
        
        # Fetch tests with result information
        tests = list(db.tests.find({'user_id': ObjectId(g.user['_id'])}))
        
        sanitized_tests = []
        for t in tests:
            test_id = str(t['_id'])
            
            # Fetch score if completed
            score_data = None
            if t.get('status') == 'completed':
                res = db.results.find_one({'test_id': t['_id']}, {'score': 1, 'total': 1, 'percentage': 1, 'passed': 1})
                if res:
                    score_data = {
                        'score': res.get('score'),
                        'total': res.get('total'),
                        'percentage': res.get('percentage'),
                        'passed': res.get('passed')
                    }
                    
            # Get associated resume filename
            if t.get('resume_id'):
                resume = db.resumes.find_one({'_id': t.get('resume_id')}, {'filename': 1})
                filename = resume.get('filename', 'Unknown Resume') if resume else 'Deleted Resume'
            else:
                filename = 'Direct Application'
            
            # Fetch interview decision
            interview = db.interviews.find_one({'test_id': t['_id']})
            interview_decision = interview.get('decision') if interview else 'Not Started'
            
            # Fetch job details if applicable
            job_title = 'General Assessment'
            if t.get('job_id'):
                job = db.jobs.find_one({'_id': t['job_id']}, {'title': 1})
                if job:
                    job_title = job.get('title')
                    
            sanitized_tests.append({
                'test_id': test_id,
                'resume_id': str(t.get('resume_id')),
                'job_id': str(t.get('job_id')) if t.get('job_id') else None,
                'job_title': job_title,
                'resume_filename': filename,
                'status': t.get('status'),
                'is_practice': t.get('is_practice', False),
                'time_limit_minutes': t.get('time_limit_minutes'),
                'created_at': t.get('created_at').isoformat() if t.get('created_at') else None,
                'results': score_data,
                'interview_decision': interview_decision
            })
            
        return jsonify({'tests': sanitized_tests}), 200
        
    except Exception as e:
        print(f"Error in my_tests: {str(e)}")
        return jsonify({'message': 'An internal error occurred while retrieving tests.'}), 500
