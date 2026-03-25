import { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../../hooks/useAuth';
import { LogOut, Users, BookOpen, BarChart3 } from 'lucide-react';

const AdminDashboard = () => {
  const { user, logout } = useAuth();
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchDashboard = async () => {
      try {
        const response = await fetch(
          `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/admin/dashboard`,
          {
            headers: {
              Authorization: `Bearer ${localStorage.getItem('token')}`,
            },
          }
        );
        const data = await response.json();
        setStats(data.stats);
      } catch (error) {
        console.error('Failed to fetch dashboard:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchDashboard();
  }, []);

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Admin Dashboard</h1>
            <p className="text-gray-600">Welcome, {user?.name}!</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {loading ? (
          <p className="text-gray-500">Loading...</p>
        ) : (
          <>
            {/* Stats Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              <div className="card">
                <div className="flex items-center gap-4">
                  <div className="p-3 bg-blue-100 rounded-lg">
                    <Users className="w-6 h-6 text-blue-600" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Total Users</p>
                    <p className="text-2xl font-bold">{stats?.total_users || 0}</p>
                  </div>
                </div>
              </div>

              <div className="card">
                <div className="flex items-center gap-4">
                  <div className="p-3 bg-purple-100 rounded-lg">
                    <Users className="w-6 h-6 text-purple-600" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Students</p>
                    <p className="text-2xl font-bold">{stats?.total_students || 0}</p>
                  </div>
                </div>
              </div>

              <div className="card">
                <div className="flex items-center gap-4">
                  <div className="p-3 bg-green-100 rounded-lg">
                    <BookOpen className="w-6 h-6 text-green-600" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Total Quizzes</p>
                    <p className="text-2xl font-bold">{stats?.total_quizzes || 0}</p>
                  </div>
                </div>
              </div>

              <div className="card">
                <div className="flex items-center gap-4">
                  <div className="p-3 bg-yellow-100 rounded-lg">
                    <BarChart3 className="w-6 h-6 text-yellow-600" />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Quiz Results</p>
                    <p className="text-2xl font-bold">{stats?.total_results || 0}</p>
                  </div>
                </div>
              </div>
            </div>

            {/* Additional Stats */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
              <div className="card">
                <h3 className="font-bold mb-2">Teachers</h3>
                <p className="text-3xl font-bold text-purple-600">{stats?.total_teachers || 0}</p>
              </div>
              <div className="card">
                <h3 className="font-bold mb-2">Active Quizzes</h3>
                <p className="text-3xl font-bold text-green-600">{stats?.active_quizzes || 0}</p>
              </div>
              <div className="card">
                <h3 className="font-bold mb-2">Total Attempts</h3>
                <p className="text-3xl font-bold text-blue-600">{stats?.total_attempts || 0}</p>
              </div>
            </div>

            {/* Quick Actions */}
            <div className="card">
              <h2 className="text-xl font-bold mb-4">Admin Actions</h2>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <div className="p-4 bg-gray-50 rounded-lg">
                  <h3 className="font-medium mb-2">User Management</h3>
                  <p className="text-sm text-gray-500 mb-3">View and manage all users</p>
                  <Link to="/admin/users" className="btn-secondary text-sm inline-block">View Users</Link>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg">
                  <h3 className="font-medium mb-2">Quiz Management</h3>
                  <p className="text-sm text-gray-500 mb-3">Schedule and manage quizzes</p>
                  <Link to="/admin/quizzes" className="btn-secondary text-sm inline-block">Manage Quizzes</Link>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg">
                  <h3 className="font-medium mb-2">Dispute Review</h3>
                  <p className="text-sm text-gray-500 mb-3">Review disputed questions</p>
                  <Link to="/admin/disputes" className="btn-secondary text-sm inline-block">View Disputes</Link>
                </div>
                <div className="p-4 bg-gray-50 rounded-lg">
                  <h3 className="font-medium mb-2">Results Review</h3>
                  <p className="text-sm text-gray-500 mb-3">View quiz results by student</p>
                  <Link to="/admin/results" className="btn-secondary text-sm inline-block">View Results</Link>
                </div>
              </div>
            </div>
          </>
        )}
      </main>
    </div>
  );
};

export default AdminDashboard;
