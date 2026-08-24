import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { setCredentials } from '@/store/authSlice';
import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';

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

      navigate('/dashboard', { replace: true });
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
    <div className="min-h-screen bg-[#0B0F14] text-slate-100 flex items-center justify-center p-4 relative overflow-hidden select-none">
      {/* Background Orbs */}
      <div className="absolute top-1/4 left-1/4 w-96 h-96 bg-amber-500/5 rounded-full blur-[100px] pointer-events-none" />
      <div className="absolute bottom-1/4 right-1/4 w-96 h-96 bg-orange-600/5 rounded-full blur-[100px] pointer-events-none" />

      <div className="w-full max-w-4xl grid md:grid-cols-2 gap-8 items-center z-10">
        {/* Left Branding Panel */}
        <div className="hidden md:flex flex-col justify-center p-8 space-y-6">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-[#111821] border border-slate-900/60 shadow-neu-raised flex items-center justify-center">
              <span className="font-serif italic text-amber-500 text-xl font-bold">K</span>
            </div>
            <span className="text-xl font-black tracking-wider text-slate-100">KAVAN</span>
          </div>

          <h1 className="text-3xl font-extrabold tracking-tight leading-none text-slate-100">
            Join KAVAN <br />
            <span className="text-amber-500 font-bold">Security Console</span>
          </h1>

          <p className="text-sm text-slate-400 leading-relaxed">
            Create an administrator profile to manage enterprise tenants, configure secure networks, and provision edge devices with active monitoring.
          </p>

          <div className="pt-2">
            <div className="p-4 bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-2xl flex items-start gap-3">
              <svg viewBox="0 0 20 20" fill="none" width="18" height="18" className="stroke-amber-500 flex-shrink-0 mt-0.5" strokeWidth="1.5">
                <rect x="3" y="11" width="14" height="6" rx="1" />
                <path d="M7 11V7a3 3 0 016 0v4" strokeLinecap="round" />
              </svg>
              <div>
                <p className="text-xs font-bold text-slate-200">Zero Trust Verification</p>
                <p className="text-[10px] text-slate-500 leading-relaxed mt-0.5">Every account setup, credential allocation, and operational logs are strictly audited.</p>
              </div>
            </div>
          </div>
        </div>

        {/* Right Form Card */}
        <div className="bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-2xl p-8 space-y-6">
          <div className="text-center md:text-left space-y-1">
            <h2 className="text-2xl font-bold text-slate-100 tracking-tight">Create Account</h2>
            <p className="text-xs text-slate-400">Register administrative profile</p>
          </div>

          {error && (
            <div className="bg-red-500/10 border border-red-500/20 text-red-400 text-xs px-4 py-3 rounded-xl flex items-center gap-2" role="alert">
              <svg viewBox="0 0 20 20" fill="none" width="16" height="16" className="flex-shrink-0">
                <circle cx="10" cy="10" r="9" stroke="currentColor" strokeWidth="1.5"/>
                <path d="M10 6v4M10 14h.01" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
              </svg>
              <span>{error}</span>
            </div>
          )}

          <form className="space-y-4" onSubmit={handleSubmit} noValidate>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label htmlFor="reg-first-name" className="text-xs font-semibold text-slate-300">First Name</label>
                <input
                  id="reg-first-name"
                  type="text"
                  className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                  placeholder="Jane"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  autoFocus
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="reg-last-name" className="text-xs font-semibold text-slate-300">Last Name</label>
                <input
                  id="reg-last-name"
                  type="text"
                  className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                  placeholder="Doe"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="reg-email" className="text-xs font-semibold text-slate-300">Email Address</label>
              <input
                id="reg-email"
                type="email"
                className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                placeholder="you@example.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
                autoComplete="email"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="reg-password" className="text-xs font-semibold text-slate-300">Password</label>
              <input
                id="reg-password"
                type="password"
                className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                placeholder="At least 8 characters"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="new-password"
                minLength={8}
              />
            </div>

            <button
              type="submit"
              className="w-full mt-2 bg-[#111821] hover:bg-[#0B0F14] border border-slate-900/60 hover:border-slate-950 shadow-neu-button hover:shadow-neu-pressed active:shadow-neu-inset text-amber-500 py-2.5 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 transition-all duration-200 disabled:opacity-40"
              disabled={isLoading || !email || !password}
            >
              {isLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-amber-500/20 border-t-amber-500 rounded-full animate-spin" />
                  Creating account...
                </>
              ) : (
                <>
                  Create Account
                  <svg viewBox="0 0 20 20" fill="none" width="16" height="16" className="stroke-amber-500" strokeWidth="1.5">
                    <path d="M5 10h10M11 6l4 4-4 4" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </>
              )}
            </button>
          </form>

          <p className="text-xs text-center text-slate-400">
            Already have an account?{' '}
            <Link to="/login" className="text-amber-500 hover:text-amber-600 font-semibold transition-colors">
              Sign in
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
