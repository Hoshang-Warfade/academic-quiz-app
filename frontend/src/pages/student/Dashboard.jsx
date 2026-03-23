import { Link } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectCurrentUser } from '../../store/authSlice';
import { useGetMyResultsQuery, useGetMyAnalyticsQuery } from '../../api/attemptApi';
import { useAuth } from '../../hooks/useAuth';
import { BookOpen, BarChart3, Trophy, LogOut, Clock, Target } from 'lucide-react';
import BadgeDisplay from '../../components/BadgeDisplay';

const StudentDashboard = () => {
  const user = useSelector(selectCurrentUser);
  const { logout } = useAuth();
  const { data: results, isLoading: resultsLoading } = useGetMyResultsQuery();
  const { data: analytics, isLoading: analyticsLoading } = useGetMyAnalyticsQuery();

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm">
        <div className="max-w-7xl mx-auto px-4 py-4 sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Student Dashboard</h1>
            <p className="text-gray-600">Welcome back, {user?.name}!</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8 sm:px-6 lg:px-8">
        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="card">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-blue-100 rounded-lg">
                <BookOpen className="w-6 h-6 text-blue-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Quizzes Taken</p>
                <p className="text-2xl font-bold">{analytics?.total_quizzes_taken || 0}</p>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-green-100 rounded-lg">
                <Target className="w-6 h-6 text-green-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Average Score</p>
                <p className="text-2xl font-bold">{analytics?.average_score?.toFixed(1) || 0}%</p>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-yellow-100 rounded-lg">
                <Trophy className="w-6 h-6 text-yellow-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Best Score</p>
                <p className="text-2xl font-bold">{analytics?.best_score?.toFixed(1) || 0}%</p>
              </div>
            </div>
          </div>

          <div className="card">
            <div className="flex items-center gap-4">
              <div className="p-3 bg-purple-100 rounded-lg">
                <BarChart3 className="w-6 h-6 text-purple-600" />
              </div>
              <div>
                <p className="text-sm text-gray-500">Badges Earned</p>
                <p className="text-2xl font-bold">{analytics?.total_badges || 0}</p>
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
          <Link to="/student/quizzes" className="card hover:shadow-lg transition-shadow">
            <div className="flex items-center gap-4">
              <div className="p-4 bg-blue-100 rounded-lg">
                <BookOpen className="w-8 h-8 text-blue-600" />
              </div>
              <div>
                <h3 className="text-lg font-semibold">Take a Quiz</h3>
                <p className="text-gray-500">Browse available quizzes</p>
              </div>
            </div>
          </Link>

          <Link to="/student/analytics" className="card hover:shadow-lg transition-shadow">
            <div className="flex items-center gap-4">
              <div className="p-4 bg-green-100 rounded-lg">
                <BarChart3 className="w-8 h-8 text-green-600" />
              </div>
              <div>
                <h3 className="text-lg font-semibold">View Analytics</h3>
                <p className="text-gray-500">See your performance</p>
              </div>
            </div>
          </Link>
        </div>

        {/* Recent Results */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4">Recent Results</h2>
          {resultsLoading ? (
            <p className="text-gray-500">Loading...</p>
          ) : results?.length > 0 ? (
            <div className="space-y-3">
              {results.slice(0, 5).map((result) => (
                <Link
                  key={result._id}
                  to={`/student/result/${result._id}`}
                  className="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                >
                  <div>
                    <p className="font-medium">{result.quiz_title}</p>
                    <p className="text-sm text-gray-500">
                      <Clock className="w-4 h-4 inline mr-1" />
                      {new Date(result.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-blue-600">{result.percentage.toFixed(1)}%</p>
                    <p className="text-sm text-gray-500">{result.obtained_marks}/{result.total_marks}</p>
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">No quiz results yet. Take a quiz to get started!</p>
          )}
        </div>
      </main>
    </div>
  );
};

export default StudentDashboard;
