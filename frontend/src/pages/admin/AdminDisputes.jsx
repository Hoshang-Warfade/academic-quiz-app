import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ArrowLeft, LogOut } from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const AdminDisputes = () => {
  const { user, logout } = useAuth();
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoadingId, setActionLoadingId] = useState('');

  const fetchDisputes = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_BASE_URL}/disputes`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || 'Failed to fetch disputes');
      }

      const data = await response.json();
      setDisputes(data?.disputes || []);
    } catch (err) {
      setError(err.message || 'Failed to fetch disputes');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDisputes();
  }, []);

  const handleResolve = async (questionId, action) => {
    setActionLoadingId(questionId);
    setError('');

    try {
      const response = await fetch(`${API_BASE_URL}/questions/${questionId}/resolve?action=${action}`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || 'Failed to resolve dispute');
      }

      setDisputes((prev) => prev.filter((item) => item._id !== questionId));
    } catch (err) {
      setError(err.message || 'Failed to resolve dispute');
    } finally {
      setActionLoadingId('');
    }
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <Link to="/admin" className="inline-flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">Dispute Review</h1>
            <p className="text-gray-600">Admin: {user?.name}</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {error && <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg text-red-700">{error}</div>}

        <div className="card overflow-x-auto">
          <h2 className="text-xl font-bold mb-4">Disputed Questions</h2>

          {loading ? (
            <p className="text-gray-500">Loading disputes...</p>
          ) : disputes.length === 0 ? (
            <p className="text-gray-500">No disputed questions found.</p>
          ) : (
            <table className="w-full min-w-180">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4">Quiz</th>
                  <th className="text-left py-3 px-4">Question</th>
                  <th className="text-left py-3 px-4">Votes</th>
                  <th className="text-left py-3 px-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {disputes.map((item) => {
                  const isBusy = actionLoadingId === item._id;
                  return (
                    <tr key={item._id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{item.quiz_title || 'Unknown Quiz'}</td>
                      <td className="py-3 px-4">{item.text || 'No question text available'}</td>
                      <td className="py-3 px-4">{item.vote_count || 0}</td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            className="btn-success text-xs"
                            disabled={isBusy}
                            onClick={() => handleResolve(item._id, 'accept')}
                          >
                            Accept
                          </button>
                          <button
                            type="button"
                            className="btn-secondary text-xs"
                            disabled={isBusy}
                            onClick={() => handleResolve(item._id, 'reject')}
                          >
                            Reject
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
};

export default AdminDisputes;
