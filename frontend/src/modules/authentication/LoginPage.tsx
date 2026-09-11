import React, { useState } from 'react';
import { useNavigate, useLocation, Link } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { setCredentials } from '@/store/authSlice';
import { apiClient } from '@/api/apiClient';
import { ENDPOINTS } from '@/api/endpoints';

export const LoginPage: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showPassword, setShowPassword] = useState(false);

  const dispatch = useDispatch();
  const navigate = useNavigate();
  const location = useLocation();

  const from = (location.state as any)?.from?.pathname || '/dashboard';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsLoading(true);

    try {
      const response = await apiClient.post(ENDPOINTS.AUTH.LOGIN, { email, password });
      const authData = response.data.data;

      dispatch(setCredentials({
        user: authData.user,
        accessToken: authData.access_token,
        refreshToken: authData.refresh_token,
      }));

      navigate(from, { replace: true });
    } catch (err: any) {
      const message =
        err?.response?.data?.message ||
        err?.response?.data?.detail ||
        err?.response?.data?.non_field_errors?.[0] ||
        'Login failed. Please check your credentials.';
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
            Control Plane <br />
            <span className="text-amber-500 font-bold">Security Dashboard</span>
          </h1>

          <p className="text-sm text-slate-400 leading-relaxed">
            Access secure multi-tenant identity controls, edge device enrollment tracking, and active incident response policies from a hardened SOC console.
          </p>

          <div className="grid grid-cols-3 gap-3 pt-4">
            <div className="p-3 bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-xl text-center">
              <p className="text-lg font-bold text-amber-500">MFA</p>
              <p className="text-[10px] text-slate-500 font-medium">Required</p>
            </div>
            <div className="p-3 bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-xl text-center">
              <p className="text-lg font-bold text-amber-500">RBAC</p>
              <p className="text-[10px] text-slate-500 font-medium">Enforced</p>
            </div>
            <div className="p-3 bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-xl text-center">
              <p className="text-lg font-bold text-amber-500">AES</p>
              <p className="text-[10px] text-slate-500 font-medium">Encrypted</p>
            </div>
          </div>
        </div>

        {/* Right Form Card */}
        <div className="bg-[#111821] border border-slate-900/40 shadow-neu-raised rounded-2xl p-8 space-y-6">
          <div className="text-center md:text-left space-y-1">
            <h2 className="text-2xl font-bold text-slate-100 tracking-tight">Sign In</h2>
            <p className="text-xs text-slate-400">Authenticate session credentials</p>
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
            <div className="space-y-1.5">
              <label htmlFor="login-email" className="text-xs font-semibold text-slate-300">Email Address</label>
              <div className="relative">
                <input
                  id="login-email"
                  type="email"
                  className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                  placeholder="you@example.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                  autoFocus
                  autoComplete="email"
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="login-password" className="text-xs font-semibold text-slate-300">Password</label>
              <div className="relative">
                <input
                  id="login-password"
                  type={showPassword ? 'text' : 'password'}
                  className="w-full bg-[#0B0F14] border border-slate-950/40 shadow-neu-inset rounded-xl px-4 py-2.5 text-sm text-slate-200 placeholder-slate-600 focus:outline-none focus:border-amber-500/30 transition-all duration-200"
                  placeholder="••••••••"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                />
                <button
                  type="button"
                  className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-300 transition-colors"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                >
                  {showPassword ? (
                    <svg viewBox="0 0 20 20" fill="none" width="16" height="16">
                      <path d="M3 3l14 14M8.7 8.7a3 3 0 004.2 4.2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                      <path d="M10 5c4 0 7 3.5 7 5 0 .7-.3 1.4-.7 2.1M4.7 7.9C3.7 8.8 3 9.8 3 10c0 1.5 3 5 7 5a7 7 0 002.1-.3" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round"/>
                    </svg>
                  ) : (
                    <svg viewBox="0 0 20 20" fill="none" width="16" height="16">
                      <path d="M10 4C5.5 4 2 8 2 10s3.5 6 8 6 8-4 8-6-3.5-6-8-6z" stroke="currentColor" strokeWidth="1.5"/>
                      <circle cx="10" cy="10" r="2.5" stroke="currentColor" strokeWidth="1.5"/>
                    </svg>
                  )}
                </button>
              </div>
            </div>

            <button
              id="login-submit-btn"
              type="submit"
              className="w-full mt-2 bg-[#111821] hover:bg-[#0B0F14] border border-slate-900/60 hover:border-slate-950 shadow-neu-button hover:shadow-neu-pressed active:shadow-neu-inset text-amber-500 py-2.5 rounded-xl font-semibold text-sm flex items-center justify-center gap-2 transition-all duration-200 disabled:opacity-40"
              disabled={isLoading || !email || !password}
            >
              {isLoading ? (
                <>
                  <div className="w-4 h-4 border-2 border-amber-500/20 border-t-amber-500 rounded-full animate-spin" />
                  Authenticating...
                </>
              ) : (
                <>
                  Sign In
                  <svg viewBox="0 0 20 20" fill="none" width="16" height="16" className="stroke-amber-500" strokeWidth="1.5">
                    <path d="M5 10h10M11 6l4 4-4 4" strokeLinecap="round" strokeLinejoin="round"/>
                  </svg>
                </>
              )}
            </button>
          </form>

          <p className="text-xs text-center text-slate-400">
            Don't have an account?{' '}
            <Link to="/register" className="text-amber-500 hover:text-amber-600 font-semibold transition-colors">
              Create one
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
};
