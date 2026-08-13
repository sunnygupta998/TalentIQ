import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { jobsAPI } from '../../api/api';
import ResumeUploader from '../../components/ResumeUploader';
import SkillsRadar from '../../components/SkillsRadar';
import { FiAward, FiArrowRight, FiCheckCircle, FiBriefcase, FiAlertCircle } from 'react-icons/fi';
import './UploadResume.css';

const UploadResume = () => {
  const [resumeId, setResumeId] = useState(null);
  const [skillsAnalysis, setSkillsAnalysis] = useState(null);
  const [error, setError] = useState('');
  const [jobDetails, setJobDetails] = useState(null);
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const jobId = searchParams.get('jobId');

  useEffect(() => {
    if (jobId) {
      jobsAPI.getJobDetails(jobId)
        .then(res => setJobDetails(res.data.job))
        .catch(console.error);
    }
  }, [jobId]);

  const handleUploadSuccess = (id, analysis) => {
    setResumeId(id);
    setSkillsAnalysis(analysis);
    setError('');
  };

  return (
    <div className="upload-resume-page-container animate-fade">
      <div className="upload-header-card glass-card">
        <div className="upload-header-text">
          <h1>{jobDetails ? `Apply for ${jobDetails.title}` : 'Upload Your Resume'}</h1>
          <p>
            AI will scan your resume, extract key technical competencies, and build your candidate profile.
            {jobDetails ? ` You are applying for the ${jobDetails.title} position.` : ''}
          </p>
        </div>
      </div>

      {error && (
        <div className="upload-alert error-alert animate-fade">
          <FiAlertCircle className="alert-icon" />
          <span>{error}</span>
        </div>
      )}

      {!skillsAnalysis ? (
        <div className="uploader-section glass-card">
          <ResumeUploader onUploadSuccess={handleUploadSuccess} />
        </div>
      ) : (
        <div className="analysis-results-container animate-slide-up">
          <div className="success-card glass-card">
            <div className="success-card-header">
              <div className="success-icon-badge">
                <FiCheckCircle size={32} />
              </div>
              <div className="success-card-info">
                <h2>Resume Analyzed Successfully!</h2>
                <p>Your technical profile has been extracted and saved. Visit the Browse Jobs page to apply for open positions and start your role-specific AI assessment.</p>
              </div>
            </div>
            
            <div className="success-card-actions">
              <button 
                onClick={() => navigate('/candidate/jobs')} 
                className="btn btn-primary btn-generate-test"
              >
                <FiBriefcase /> Browse Jobs to Apply <FiArrowRight />
              </button>

              <button 
                onClick={() => navigate('/candidate/dashboard')} 
                className="btn btn-secondary"
              >
                Go to Dashboard
              </button>
            </div>
          </div>

          <div className="analysis-details-section">
            <div className="section-header">
              <h3><FiAward /> Extracted Technical Profile</h3>
            </div>
            <SkillsRadar skillsAnalysis={skillsAnalysis} />
          </div>
        </div>
      )}
    </div>
  );
};

export default UploadResume;
