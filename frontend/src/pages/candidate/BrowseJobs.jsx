import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { jobsAPI, testAPI } from '../../api/api';
import { FiBriefcase, FiArrowRight, FiCheckCircle, FiZap } from 'react-icons/fi';
import './BrowseJobs.css';

const BrowseJobs = () => {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [applyingJobId, setApplyingJobId] = useState(null);
  const [practicingJobId, setPracticingJobId] = useState(null);
  const navigate = useNavigate();

  useEffect(() => {
    const fetchJobs = async () => {
      try {
        const res = await jobsAPI.getActiveJobs();
        setJobs(res.data.jobs);
      } catch (err) {
        console.error("Failed to load jobs", err);
      } finally {
        setLoading(false);
      }
    };
    fetchJobs();
  }, []);

  const handleStartAssessment = async (jobId) => {
    setApplyingJobId(jobId);
    try {
      const res = await testAPI.generateForJob(jobId);
      const testId = res.data.test_id;
      navigate(`/candidate/test/${testId}`);
    } catch (err) {
      console.error(err);
      alert(err.response?.data?.message || 'Failed to start assessment. You may have already taken this assessment.');
    } finally {
      setApplyingJobId(null);
    }
  };

  const handlePractice = async (jobId) => {
    setPracticingJobId(jobId);
    try {
      const res = await testAPI.generatePracticeForJob(jobId);
      const testId = res.data.test_id;
      navigate(`/candidate/test/${testId}`);
    } catch (err) {
      console.error(err);
      alert(err.response?.data?.message || 'Practice mode is currently disabled.');
    } finally {
      setPracticingJobId(null);
    }
  };

  if (loading) {
    return (
      <div className="spinner-container">
        <div className="spinner"></div>
        <p>Finding Opportunities...</p>
      </div>
    );
  }

  return (
    <div className="browse-jobs-container animate-fade">
      <div className="dashboard-hero glass-card" style={{ marginBottom: '2rem' }}>
        <div className="hero-content">
          <h1>Active Opportunities</h1>
          <p>Browse open positions and apply directly. Our AI will assess your skills specifically for the role you choose.</p>
        </div>
      </div>

      <div className="jobs-board-grid">
        {jobs.map(job => (
          <div key={job._id} className="job-board-card glass-card">
            <div className="job-card-header">
              <h2>{job.title}</h2>
              <span className="badge badge-info">{job.experience_level}</span>
            </div>
            
            <p className="job-description">{job.description}</p>
            
            <div className="tech-stack">
              <h4>Required Stack:</h4>
              <div className="tags">
                {job.technologies.map((tech, i) => (
                  <span key={i} className="tech-tag">{tech}</span>
                ))}
              </div>
            </div>

            <div className="job-action-footer">
              <div className="perks">
                <span><FiCheckCircle /> Tailored AI Assessment</span>
                <span><FiCheckCircle /> Instant Feedback</span>
              </div>
              <div style={{ display: 'flex', gap: '0.75rem' }}>
                <button 
                  className="btn btn-secondary" 
                  onClick={() => handlePractice(job._id)}
                  disabled={applyingJobId === job._id || practicingJobId === job._id}
                  title="Take an unlimited practice assessment"
                >
                  <FiZap /> {practicingJobId === job._id ? 'Generating...' : 'Practice'}
                </button>
                <button 
                  className="btn btn-primary" 
                  onClick={() => handleStartAssessment(job._id)}
                  disabled={applyingJobId === job._id || practicingJobId === job._id}
                >
                  {applyingJobId === job._id ? 'Generating...' : 'Start Assessment'} <FiArrowRight />
                </button>
              </div>
            </div>
          </div>
        ))}
        {jobs.length === 0 && (
          <div className="empty-state glass-card">
            <FiBriefcase className="empty-icon" />
            <h3>No open positions at the moment</h3>
            <p>Please check back later for new opportunities.</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default BrowseJobs;
