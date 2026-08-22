import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { setCredentials } from '@/store/authSlice';
import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';
import './LoginPage.css';

export const RegisterPage: React.FC = () => {
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  const dispatch = useDispatch();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      await apiClient.post(ENDPOINTS.AUTH.REGISTER, {
        email, password, first_name: firstName, last_name: lastName,
      });

      // Auto-login right after successful registration
      const loginResponse = await apiClient.post(ENDPOINTS.AUTH.LOGIN, { email, password });
      const authData = loginResponse.data.data;

      dispatch(setCredentials({
        user: authData.user,
        accessToken: authData.access_token,
        refreshToken: authData.refresh_token,
      }));

      navigate('/catalog', { replace: true });
    } catch (err: any) {
      const message =
        err?.response?.data?.message ||
        err?.response?.data?.detail ||
        err?.response?.data?.email?.[0] ||
        err?.response?.data?.password?.[0] ||
        'Registration failed. Please check your details.';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="login-page">
      <div className="login-bg">
        <div className="login-bg-orb login-bg-orb--1" />
        <div className="login-bg-orb login-bg-orb--2" />
        <div className="login-bg-orb login-bg-orb--3" />
        <div className="login-grid-overlay" />
      </div>

      <div className="login-container">
        <div className="login-brand-panel">
          <div className="login-brand-content">
            <div className="login-logo">
              <div className="login-logo-icon">
                <svg viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg">
                  <path d="M8 20L20 8L32 20L20 32L8 20Z" fill="url(#logoGrad2)" />
                  <path d="M14 20L20 14L26 20L20 26L14 20Z" fill="rgba(255,255,255,0.3)" />
                  <defs>
                    <linearGradient id="logoGrad2" x1="8" y1="8" x2="32" y2="32" gradientUnits="userSpaceOnUse">
                      <stop stopColor="#7C3AED" />
                      <stop offset="1" stopColor="#06B6D4" />
                    </linearGradient>
                  </defs>
                </svg>
              </div>
              <span className="login-logo-text">KAVAN</span>
            </div>
            <h1 className="login-brand-title">
              Create Your<br />
              <span className="login-brand-highlight">Customer Account</span>
            </h1>
            <p className="login-brand-subtitle">
              Passwords are hashed, never stored in plain text. Every
              login, order, and stock change is written to a structured
              audit trail.
            </p>
          </div>
        </div>

        <div className="login-form-panel">
          <div className="login-card">
            <div className="login-card-header">
              <h2 className="login-card-title">Sign Up</h2>
              <p className="login-card-subtitle">It only takes a minute</p>
            </div>

            {error && (
              <div className="login-error" role="alert">
                <svg viewBox="0 0 20 20" fill="none" width="18" height="18">
                  <circle cx="10" cy="10" r="9" stroke="#f87171" strokeWidth="1.5"/>
                  <path d="M10 6v4M10 14h.01" stroke="#f87171" strokeWidth="1.5" strokeLinecap="round"/>
                </svg>
                {error}
              </div>
            )}

            <form className="login-form" onSubmit={handleSubmit} noValidate>
              <div style={{ display: 'flex', gap: '0.75rem' }}>
                <div className="login-field" style={{ flex: 1 }}>
                  <label htmlFor="reg-first-name" className="login-label">First Name</label>
                  <div className="login-input-wrapper">
                    <input
                      id="reg-first-name"
                      type="text"
                      className="login-input"
                      placeholder="Jane"
                      value={firstName}
                      onChange={(e) => setFirstName(e.target.value)}
                      autoFocus
                    />
                  </div>
                </div>
                <div className="login-field" style={{ flex: 1 }}>
                  <label htmlFor="reg-last-name" className="login-label">Last Name</label>
                  <div className="login-input-wrapper">
                    <input
                      id="reg-last-name"
                      type="text"
                      className="login-input"
                      placeholder="Doe"
                      value={lastName}
                      onChange={(e) => setLastName(e.target.value)}
                    />
                  </div>
                </div>
              </div>

              <div className="login-field">
                <label htmlFor="reg-email" className="login-label">Email Address</label>
                <div className="login-input-wrapper">
                  <svg className="login-input-icon" viewBox="0 0 20 20" fill="none" width="18" height="18">
                    <path d="M3 5h14l-7 7-7-7z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round"/>
                    <rect x="3" y="5" width="14" height="11" rx="1" stroke="currentColor" strokeWidth="1.5"/>
                  </svg>
                  <input
                    id="reg-email"
                    type="email"
                    className="login-input"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    autoComplete="email"
                  />
                </div>
              </div>

              <div className="login-field">
                <label htmlFor="reg-password" className="login-label">Password</label>
                <div className="login-input-wrapper">
                  <svg className="login-input-icon" viewBox="0 0 20 20" fill="none" width="18" height="18">
                    <rect x="4" y="9" width="12" height="9" rx="2" stroke="currentColor" strokeWidth="1.5"/>
                    <path d="M7 9V6a3 3 0 016 0v3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                  </svg>
                  <input
                    id="reg-password"
                    type="password"
                    className="login-input"
                    placeholder="At least 8 characters"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    autoComplete="new-password"
                    minLength={8}
                  />
                </div>
              </div>

              <button
                type="submit"
                className="login-btn"
                disabled={isLoading || !email || !password}
              >
                {isLoading ? (
                  <>
                    <div className="login-btn-spinner" />
                    Creating account...
                  </>
                ) : (
                  <>
                    Create Account
                    <svg viewBox="0 0 20 20" fill="none" width="18" height="18">
                      <path d="M5 10h10M11 6l4 4-4 4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round"/>
                    </svg>
                  </>
                )}
              </button>
            </form>

            <p className="login-footer">
              Already have an account? <Link to="/login" style={{ color: '#7C3AED', fontWeight: 600 }}>Sign in</Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};
