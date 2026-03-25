import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useLoginMutation } from '../../api/authApi';
import { useAuth } from '../../hooks/useAuth';
import { ShieldCheck, Mail, Lock, AlertCircle } from 'lucide-react';

const AdminLogin = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const [login, { isLoading }] = useLoginMutation();
  const { login: handleLoginSuccess } = useAuth();

  const getErrorMessage = (err) => {
    if (err?.status === 'FETCH_ERROR') {
      return 'Unable to reach server at http://localhost:8000. Start backend and try again.';
    }
    if (typeof err?.data?.detail === 'string') {
      if (err.data.detail.includes('at most 72 characters')) {
        return 'Password is too long. Use up to 72 characters.';
      }
      return err.data.detail;
    }
    return 'Login failed. Please try again.';
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const result = await login({ email: email.trim(), password }).unwrap();

      if (result?.user?.role !== 'admin') {
        setError('This account is not an admin account. Use regular login instead.');
        return;
      }

      handleLoginSuccess(result);
    } catch (err) {
      setError(getErrorMessage(err));
    }
  };

  return (
    <div className="page-shell flex items-center justify-center bg-linear-to-br from-slate-50 via-blue-50 to-indigo-100 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-md w-full">
        <div className="card shadow-xl border-indigo-100">
          <div className="text-center mb-8">
            <div className="mx-auto w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center mb-4">
              <ShieldCheck className="w-8 h-8 text-blue-600" />
            </div>
            <h2 className="text-3xl font-bold text-gray-900">Admin Login</h2>
            <p className="mt-2 text-gray-600">Sign in with your admin account</p>
          </div>

          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700">
              <AlertCircle className="w-5 h-5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="email" className="label">Email Address</label>
              <div className="input-with-icon-wrapper">
                <span className="input-with-icon-gutter">
                  <Mail className="w-5 h-5" />
                </span>
                <input
                  id="email"
                  type="email"
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    if (error) setError('');
                  }}
                  required
                  className="input-field input-with-icon"
                  placeholder={email ? '' : 'admin@example.com'}
                />
              </div>
            </div>

            <div>
              <label htmlFor="password" className="label">Password</label>
              <div className="input-with-icon-wrapper">
                <span className="input-with-icon-gutter">
                  <Lock className="w-5 h-5" />
                </span>
                <input
                  id="password"
                  type="password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    if (error) setError('');
                  }}
                  required
                  maxLength={72}
                  className="input-field input-with-icon"
                  placeholder={password ? '' : '••••••••'}
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading}
              className="btn-primary w-full flex items-center justify-center gap-2"
            >
              {isLoading ? (
                <>
                  <span className="animate-spin">⏳</span>
                  Signing In...
                </>
              ) : (
                <>
                  <ShieldCheck className="w-5 h-5" />
                  Admin Sign In
                </>
              )}
            </button>
          </form>

          <div className="mt-6 text-center space-y-1">
            <p className="text-gray-600">
              Staff or student account?{' '}
              <Link to="/login" className="text-blue-600 hover:text-blue-700 font-medium">
                Use regular login
              </Link>
            </p>
            <p className="text-gray-600">
              Need a new account?{' '}
              <Link to="/register" className="text-blue-600 hover:text-blue-700 font-medium">
                Sign up
              </Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default AdminLogin;
