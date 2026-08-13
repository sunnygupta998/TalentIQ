import google.generativeai as genai
import json
from flask import current_app
from utils.ai_clients import get_gemini_model, get_groq_client


def _build_mcq_prompt(skills_analysis, settings, job_context=None):
    """Build the MCQ generation prompt from skills and settings."""
    questions_per_test = settings.get('questions_per_test', 20)
    difficulty_mix = settings.get('difficulty_mix', {'easy': 30, 'medium': 50, 'hard': 20})
    
    easy_count = int(round(questions_per_test * difficulty_mix.get('easy', 30) / 100))
    medium_count = int(round(questions_per_test * difficulty_mix.get('medium', 50) / 100))
    hard_count = questions_per_test - easy_count - medium_count
    
    skills_list = []
    for skill in skills_analysis.get('skills', []):
        skills_list.append(f"{skill.get('name')} ({skill.get('proficiency', 'intermediate')})")
    
    skills_str = ", ".join(skills_list) if skills_list else "General Software Development"
    domain = skills_analysis.get('domain', 'Software Development')
    experience_years = skills_analysis.get('experience_years', 2)
    suggested_topics = ", ".join(skills_analysis.get('suggested_topics', []))

    job_instruction = ""
    if job_context:
        job_title = job_context.get('title', 'Software Engineer')
        job_tech = ", ".join(job_context.get('technologies', []))
        job_exp = job_context.get('experience_level', 'Any')
        job_instruction = (
            f"CRITICAL JOB CONTEXT:\n"
            f"You are hiring for the role of '{job_title}'. The required technologies for this job are: {job_tech}.\n"
            f"The target experience level for this job is: {job_exp}.\n"
            f"Ensure the generated questions strictly test the candidate's proficiency in the required job technologies ({job_tech}) "
            f"and adapt the difficulty to the target experience level ({job_exp}), while also factoring in the candidate's resume skills.\n\n"
        )

    return (
        "You are an expert technical interviewer. Your task is to generate high-quality, professional multiple-choice questions (MCQs) "
        "to test a candidate's technical skills.\n\n"
        f"{job_instruction}"
        f"Candidate Resume Domain: {domain}\n"
        f"Candidate Resume Experience Level: {experience_years} years\n"
        f"Candidate Resume Skills: {skills_str}\n"
        f"Resume Suggested Topics: {suggested_topics}\n\n"
        f"You must generate EXACTLY {questions_per_test} questions in total with the following difficulty breakdown:\n"
        f"- {easy_count} Easy questions\n"
        f"- {medium_count} Medium questions\n"
        f"- {hard_count} Hard questions\n\n"
        "Ensure all questions are directly relevant to the candidate's skills AND the job requirements. "
        "For each question, provide 4 options (A, B, C, D), indicate the correct answer, give a clear explanation, and categorize it by skill and difficulty.\n\n"
        "You must return ONLY a valid JSON object. Do not include any introductory or concluding text, and do not use markdown code block wrappers (like ```json). "
        "The JSON object must have exactly the following structure:\n"
        "{\n"
        "  \"questions\": [\n"
        "     {\n"
        "        \"id\": 1,\n"
        "        \"question\": \"Question text here...\",\n"
        "        \"options\": {\n"
        "           \"A\": \"Option A text\",\n"
        "           \"B\": \"Option B text\",\n"
        "           \"C\": \"Option C text\",\n"
        "           \"D\": \"Option D text\"\n"
        "        },\n"
        "        \"correct_answer\": \"A\",\n"
        "        \"explanation\": \"Explanation of why this answer is correct...\",\n"
        "        \"difficulty\": \"easy|medium|hard\",\n"
        "        \"skill_category\": \"The name of the skill tested (e.g. React, Python, Docker)\"\n"
        "     }\n"
        "  ]\n"
        "}"
    )

def _generate_with_gemini(prompt):
    """Try generating questions with Gemini (higher quality)."""
    model = get_gemini_model()
    if not model:
        raise ValueError("GEMINI_API_KEY not configured, skipping to Groq.")
    
    response = model.generate_content(
        f"{prompt}\n\nGenerate the technical MCQ question set now.",
        generation_config=genai.types.GenerationConfig(
            temperature=0.5,
            max_output_tokens=8192,
            response_mime_type="application/json"
        )
    )
    return json.loads(response.text).get('questions', [])

def _generate_with_groq(prompt):
    """Fallback: generate questions with Groq Llama (ultra-fast)."""
    client = get_groq_client()
    if not client:
        raise ValueError("GROQ_API_KEY not configured either. Cannot generate questions.")
    
    response = client.chat.completions.create(
        messages=[
            {"role": "system", "content": prompt},
            {"role": "user", "content": "Generate the technical MCQ question set now."}
        ],
        model="llama-3.3-70b-versatile",
        temperature=0.5,
        max_completion_tokens=4096,
        response_format={"type": "json_object"}
    )
    return json.loads(response.choices[0].message.content).get('questions', [])

def _get_fallback_questions(questions_per_test):
    """Return fallback questions if both APIs fail."""
    fallback_questions = []
    for i in range(1, questions_per_test + 1):
        fallback_questions.append({
            "id": i,
            "question": f"Sample Technical Question {i} - What is the purpose of a database index?",
            "options": {
                "A": "To compress data size on disk",
                "B": "To secure data from external threats",
                "C": "To speed up retrieval of data rows from tables",
                "D": "To perform database backups automatically"
            },
            "correct_answer": "C",
            "explanation": "A database index is a data structure that improves the speed of data retrieval operations on a database table.",
            "difficulty": "medium" if i % 2 == 0 else "easy",
            "skill_category": "Database"
        })
    return fallback_questions

def generate_questions(skills_analysis, settings, job_context=None):
    """
    Generates MCQ questions using AI. Tries Gemini first for quality,
    falls back to Groq if Gemini hits rate limits or errors.
    """
    prompt = _build_mcq_prompt(skills_analysis, settings, job_context)
    questions_per_test = settings.get('questions_per_test', 20)
    
    # Try Gemini first
    try:
        questions = _generate_with_gemini(prompt)
        print("[OK] MCQs generated with Gemini")
        return questions
    except Exception as gemini_err:
        print(f"[WARN] Gemini failed ({str(gemini_err)}), falling back to Groq...")
    
    # Fallback to Groq
    try:
        questions = _generate_with_groq(prompt)
        print("[OK] MCQs generated with Groq (fallback)")
        return questions
    except Exception as groq_err:
        print(f"[ERROR] Groq also failed: {str(groq_err)}")
        return _get_fallback_questions(questions_per_test)
