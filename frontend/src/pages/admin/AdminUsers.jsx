import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { ArrowLeft, LogOut, Trash2 } from 'lucide-react';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const AdminUsers = () => {
  const { user, logout } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoadingId, setActionLoadingId] = useState('');

  const fetchUsers = async () => {
    setLoading(true);
    setError('');

    try {
      const response = await fetch(`${API_BASE_URL}/admin/users`, {
        headers: {
          Authorization: `Bearer ${localStorage.getItem('token')}`,
        },
      });

      if (!response.ok) {
        const payload = await response.json().catch(() => ({}));
        throw new Error(payload.detail || 'Failed to load users');
      }

      const data = await response.json();
      setUsers(data);
    } catch (err) {
      setError(err.message || 'Failed to load users');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers();
  }, []);

  const runAction = async (url, options = {}) => {
    const response = await fetch(url, {
      ...options,
      headers: {
        Authorization: `Bearer ${localStorage.getItem('token')}`,
        ...(options.headers || {}),
      },
    });

    if (!response.ok) {
      const payload = await response.json().catch(() => ({}));
      throw new Error(payload.detail || 'Action failed');
    }

    return response.json().catch(() => ({}));
  };

  const handleToggleStatus = async (targetUser) => {
    setActionLoadingId(targetUser._id);
    setError('');

    try {
      await runAction(
        `${API_BASE_URL}/admin/users/${targetUser._id}/status?is_active=${targetUser.is_active ? 'false' : 'true'}`,
        { method: 'PATCH' }
      );
      await fetchUsers();
    } catch (err) {
      setError(err.message || 'Failed to update user status');
    } finally {
      setActionLoadingId('');
    }
  };

  const handleRoleChange = async (targetUser, role) => {
    setActionLoadingId(targetUser._id);
    setError('');

    try {
      await runAction(`${API_BASE_URL}/admin/users/${targetUser._id}/role?role=${role}`, {
        method: 'PATCH',
      });
      await fetchUsers();
    } catch (err) {
      setError(err.message || 'Failed to update user role');
    } finally {
      setActionLoadingId('');
    }
  };

  const handleDelete = async (targetUser) => {
    const confirmed = window.confirm(`Delete ${targetUser.name} (${targetUser.email})? This cannot be undone.`);
    if (!confirmed) return;

    setActionLoadingId(targetUser._id);
    setError('');

    try {
      await runAction(`${API_BASE_URL}/admin/users/${targetUser._id}`, {
        method: 'DELETE',
      });
      await fetchUsers();
    } catch (err) {
      setError(err.message || 'Failed to delete user');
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
            <h1 className="text-2xl font-bold text-gray-900">User Management</h1>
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
          <h2 className="text-xl font-bold mb-4">All Users</h2>

          {loading ? (
            <p className="text-gray-500">Loading users...</p>
          ) : users.length === 0 ? (
            <p className="text-gray-500">No users found.</p>
          ) : (
            <table className="w-full min-w-[760px]">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4">Name</th>
                  <th className="text-left py-3 px-4">Email</th>
                  <th className="text-left py-3 px-4">Role</th>
                  <th className="text-left py-3 px-4">Status</th>
                  <th className="text-left py-3 px-4">Created</th>
                  <th className="text-left py-3 px-4">Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((item) => {
                  const isSelf = item._id === user?._id;
                  const isBusy = actionLoadingId === item._id;

                  return (
                    <tr key={item._id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{item.name}</td>
                      <td className="py-3 px-4">{item.email}</td>
                      <td className="py-3 px-4 capitalize">{item.role}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-1 text-xs font-medium rounded ${
                            item.is_active ? 'bg-green-100 text-green-700' : 'bg-gray-200 text-gray-700'
                          }`}
                        >
                          {item.is_active ? 'Active' : 'Inactive'}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-sm text-gray-500">{new Date(item.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2 flex-wrap">
                          <button
                            type="button"
                            className="btn-secondary text-xs"
                            disabled={isSelf || isBusy}
                            onClick={() => handleToggleStatus(item)}
                          >
                            {item.is_active ? 'Deactivate' : 'Activate'}
                          </button>

                          <select
                            className="input-field text-xs max-w-[120px]"
                            value={item.role}
                            disabled={isSelf || isBusy}
                            onChange={(e) => handleRoleChange(item, e.target.value)}
                          >
                            <option value="student">student</option>
                            <option value="teacher">teacher</option>
                            <option value="admin">admin</option>
                          </select>

                          <button
                            type="button"
                            className="btn-secondary text-xs text-red-600"
                            disabled={isSelf || isBusy}
                            onClick={() => handleDelete(item)}
                            title="Delete user"
                          >
                            <Trash2 className="w-3.5 h-3.5" />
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

export default AdminUsers;
