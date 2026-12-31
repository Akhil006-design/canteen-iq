import React, { useState } from 'react';
import { useNavigate, useSearchParams, Link } from 'react-router-dom';
import { Leaf, Lock, Mail, User, ArrowRight } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function AuthPage() {
  const [searchParams] = useSearchParams();
  const [isRegister, setIsRegister] = useState(searchParams.get('mode') === 'register');
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('admin@canteeniq.demo');
  const [password, setPassword] = useState('Admin@123');
  const [role, setRole] = useState('admin');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const { login, register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      const user = isRegister
        ? await register({ full_name: fullName, email, password, role })
        : await login(email, password);
      if (user.role === 'student') navigate('/student');
      else navigate('/app/overview');
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const quickFill = (e: string, p: string) => {
    setIsRegister(false);
    setEmail(e);
    setPassword(p);
    setError('');
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-ivory px-4 py-12">
      <div className="w-full max-w-md">
        <div className="mb-8 text-center">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-forest text-white">
              <Leaf className="h-5 w-5" />
            </div>
            <span className="font-display text-2xl font-bold text-forest">CanteenIQ</span>
          </Link>
          <p className="mt-2 text-sm text-muted">
            {isRegister ? 'Create your institution account' : 'Sign in to your operational workspace'}
          </p>
        </div>

        <div className="card-surface p-7">
          {error && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {isRegister && (
              <div>
                <label className="mb-1 block text-xs font-medium text-charcoal">Full Name</label>
                <div className="relative">
                  <User className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
                  <input
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Arjun Mehta"
                    className="w-full rounded-lg border border-border bg-white py-2 pl-9 pr-3 text-sm focus:border-primary focus:outline-none"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="mb-1 block text-xs font-medium text-charcoal">Email Address</label>
              <div className="relative">
                <Mail className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-lg border border-border bg-white py-2 pl-9 pr-3 text-sm focus:border-primary focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="mb-1 block text-xs font-medium text-charcoal">Password</label>
              <div className="relative">
                <Lock className="absolute left-3 top-2.5 h-4 w-4 text-muted" />
                <input
                  type="password"
                  required
                  minLength={6}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-border bg-white py-2 pl-9 pr-3 text-sm focus:border-primary focus:outline-none"
                />
              </div>
            </div>

            {isRegister && (
              <div>
                <label className="mb-1 block text-xs font-medium text-charcoal">Role</label>
                <select
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                  className="w-full rounded-lg border border-border bg-white py-2 px-3 text-sm focus:border-primary focus:outline-none"
                >
                  <option value="admin">Canteen Administrator</option>
                  <option value="kitchen_manager">Kitchen Manager</option>
                  <option value="management">Management / Owner</option>
                  <option value="student">Student (Read-only Menu)</option>
                </select>
              </div>
            )}

            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
              {submitting ? 'Please wait...' : isRegister ? 'Create Account' : 'Sign In'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>

          <div className="mt-5 text-center text-xs text-muted">
            {isRegister ? 'Already have an account?' : "Don't have an account?"}{' '}
            <button
              onClick={() => { setIsRegister(!isRegister); setError(''); }}
              className="font-semibold text-primary hover:underline"
            >
              {isRegister ? 'Sign In' : 'Register'}
            </button>
          </div>
        </div>

        {/* Demo quick-fill helper */}
        <div className="mt-6 rounded-xl border border-border bg-white p-4">
          <p className="text-xs font-semibold uppercase tracking-wider text-muted mb-2.5">Demo Accounts (Quick Fill)</p>
          <div className="grid grid-cols-2 gap-2 text-xs">
            <button onClick={() => quickFill('admin@canteeniq.demo', 'Admin@123')} className="rounded-lg border border-border px-2.5 py-2 text-left hover:bg-mint/60">
              <div className="font-semibold text-forest">Admin</div>
              <div className="text-muted truncate">admin@canteeniq.demo</div>
            </button>
            <button onClick={() => quickFill('kitchen@canteeniq.demo', 'Kitchen@123')} className="rounded-lg border border-border px-2.5 py-2 text-left hover:bg-mint/60">
              <div className="font-semibold text-forest">Kitchen Mgr</div>
              <div className="text-muted truncate">kitchen@canteeniq.demo</div>
            </button>
            <button onClick={() => quickFill('management@canteeniq.demo', 'Manage@123')} className="rounded-lg border border-border px-2.5 py-2 text-left hover:bg-mint/60">
              <div className="font-semibold text-forest">Management</div>
              <div className="text-muted truncate">management@canteeniq.demo</div>
            </button>
            <button onClick={() => quickFill('student@canteeniq.demo', 'Student@123')} className="rounded-lg border border-border px-2.5 py-2 text-left hover:bg-mint/60">
              <div className="font-semibold text-forest">Student</div>
              <div className="text-muted truncate">student@canteeniq.demo</div>
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
