import React, { useState, useEffect } from 'react';
import { jobsAPI } from '../../api/api';
import { FiPlus, FiEdit2, FiTrash2, FiUsers, FiX } from 'react-icons/fi';
import './JobsList.css';

const JobsList = () => {
  const [jobs, setJobs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showModal, setShowModal] = useState(false);
  const [editingJob, setEditingJob] = useState(null);

  // Form state
  const [formData, setFormData] = useState({
    title: '',
    description: '',
    technologies: '',
    experience_level: 'Any',
    custom_questions: '',
    is_active: true
  });

  const fetchJobs = async () => {
    try {
      setLoading(true);
      const res = await jobsAPI.getAdminJobs();
      setJobs(res.data.jobs);
    } catch (err) {
      console.error("Failed to load jobs", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchJobs();
  }, []);

  const handleOpenModal = (job = null) => {
    if (job) {
      setEditingJob(job);
      setFormData({
        title: job.title,
        description: job.description,
        technologies: job.technologies.join(', '),
        experience_level: job.experience_level,
        custom_questions: job.custom_questions.join('\n'),
        is_active: job.is_active
      });
    } else {
      setEditingJob(null);
      setFormData({
        title: '',
        description: '',
        technologies: '',
        experience_level: 'Any',
        custom_questions: '',
        is_active: true
      });
    }
    setShowModal(true);
  };

  useEffect(() => {
    const handleKeyDown = (e) => {
      if (e.key === 'Escape' && showModal) {
        handleCloseModal();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [showModal]);

  const handleCloseModal = () => {
    setShowModal(false);
    setEditingJob(null);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    
    // Parse comma separated and newline separated fields
    const techArray = formData.technologies.split(',').map(s => s.trim()).filter(s => s);
    const questionsArray = formData.custom_questions.split('\n').map(s => s.trim()).filter(s => s);

    const payload = {
      ...formData,
      technologies: techArray,
      custom_questions: questionsArray
    };

    try {
      if (editingJob) {
        await jobsAPI.updateJob(editingJob._id, payload);
      } else {
        await jobsAPI.createJob(payload);
      }
      setShowModal(false);
      fetchJobs();
    } catch (err) {
      console.error("Failed to save job", err);
      alert(err.response?.data?.message || "Failed to save job");
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm("Are you sure you want to delete this job posting? All associated resumes and tests will lose this job's context.")) {
      try {
        await jobsAPI.deleteJob(id);
        fetchJobs();
      } catch (err) {
        console.error("Failed to delete job", err);
      }
    }
  };

  if (loading) {
    return (
      <div className="spinner-container">
        <div className="spinner"></div>
        <p>Loading Jobs...</p>
      </div>
    );
  }

  return (
    <div className="admin-jobs-container animate-fade">
      <div className="page-header">
        <h1>Job Postings</h1>
        <button className="btn btn-primary" onClick={() => handleOpenModal()}>
          <FiPlus /> Create Job
        </button>
      </div>

      <div className="jobs-grid">
        {jobs.map(job => (
          <div key={job._id} className={`job-card glass-card ${!job.is_active ? 'inactive' : ''}`}>
            <div className="job-card-header">
              <h3>{job.title}</h3>
              <span className={`badge ${job.is_active ? 'badge-success' : 'badge-error'}`}>
                {job.is_active ? 'Active' : 'Inactive'}
              </span>
            </div>
            
            <p className="job-desc-preview">{job.description.substring(0, 100)}...</p>
            
            <div className="job-meta">
              <span className="meta-item"><FiUsers /> {job.applicant_count || 0} Applicants</span>
              <span className="meta-item badge badge-info">{job.experience_level}</span>
            </div>
            
            <div className="job-tags">
              {job.technologies.slice(0, 3).map((tech, i) => (
                <span key={i} className="tech-tag">{tech}</span>
              ))}
              {job.technologies.length > 3 && <span className="tech-tag">+{job.technologies.length - 3}</span>}
            </div>

            <div className="job-actions">
              <button className="btn btn-secondary btn-sm" onClick={() => handleOpenModal(job)}>
                <FiEdit2 /> Edit
              </button>
              <button className="btn btn-secondary btn-sm danger-btn" onClick={() => handleDelete(job._id)}>
                <FiTrash2 />
              </button>
            </div>
          </div>
        ))}
        {jobs.length === 0 && (
          <div className="empty-state">
            <p>No job postings found. Create one to get started.</p>
          </div>
        )}
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={handleCloseModal}>
          <div className="modal-content job-modal" onClick={e => e.stopPropagation()}>
            <div className="modal-header">
              <h2>{editingJob ? 'Edit Job' : 'Create Job Posting'}</h2>
              <button className="close-btn" onClick={handleCloseModal}><FiX /></button>
            </div>
            
            <form onSubmit={handleSave} className="job-form">
              <div className="form-group">
                <label className="form-label">Job Title</label>
                <input 
                  type="text" 
                  value={formData.title} 
                  onChange={(e) => setFormData({...formData, title: e.target.value})} 
                  required 
                  className="form-input"
                  placeholder="e.g. Senior Frontend Engineer"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Description</label>
                <textarea 
                  value={formData.description} 
                  onChange={(e) => setFormData({...formData, description: e.target.value})} 
                  required 
                  className="form-input"
                  rows={4}
                  placeholder="Brief role description..."
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Experience Level</label>
                  <select 
                    value={formData.experience_level} 
                    onChange={(e) => setFormData({...formData, experience_level: e.target.value})}
                    className="form-input"
                  >
                    <option value="Any">Any</option>
                    <option value="Junior">Junior (0-2 years)</option>
                    <option value="Mid-Level">Mid-Level (3-5 years)</option>
                    <option value="Senior">Senior (5+ years)</option>
                  </select>
                </div>
                
                <div className="form-group toggle-group">
                  <label className="form-label">Active Status</label>
                  <label className="toggle-switch">
                    <input 
                      type="checkbox" 
                      checked={formData.is_active} 
                      onChange={(e) => setFormData({...formData, is_active: e.target.checked})}
                    />
                    <span className="slider"></span>
                  </label>
                </div>
              </div>

              <div className="form-group">
                <label className="form-label">Technologies (Comma separated)</label>
                <input 
                  type="text" 
                  value={formData.technologies} 
                  onChange={(e) => setFormData({...formData, technologies: e.target.value})} 
                  className="form-input"
                  placeholder="React, Node.js, MongoDB"
                />
              </div>

              <div className="form-group">
                <label className="form-label">Custom Interview Questions (One per line)</label>
                <textarea 
                  value={formData.custom_questions} 
                  onChange={(e) => setFormData({...formData, custom_questions: e.target.value})} 
                  className="form-input"
                  rows={4}
                  placeholder="Ask them how they would optimize a slow React component..."
                />
                <small className="form-hint">The AI Interviewer will weave these into the live interview.</small>
              </div>

              <div className="modal-actions">
                <button type="button" className="btn btn-secondary" onClick={handleCloseModal}>Cancel</button>
                <button type="submit" className="btn btn-primary">{editingJob ? 'Save Changes' : 'Create Job'}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};

export default JobsList;
