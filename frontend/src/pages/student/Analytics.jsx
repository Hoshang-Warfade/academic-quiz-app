import { Link } from 'react-router-dom';
import { useGetMyAnalyticsQuery } from '../../api/attemptApi';
import { ArrowLeft, TrendingUp, Award, BookOpen, Target } from 'lucide-react';

const Analytics = () => {
  const { data: analytics, isLoading } = useGetMyAnalyticsQuery();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-gray-600">Loading analytics...</p>
      </div>
    );
  }

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner max-w-4xl">
          <Link to="/student" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">My Analytics</h1>
        </div>
      </header>

      <main className="page-main max-w-4xl space-y-6">
        {/* Stats Overview */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="card text-center">
            <BookOpen className="w-8 h-8 text-blue-600 mx-auto mb-2" />
            <p className="text-3xl font-bold">{analytics?.total_quizzes_taken || 0}</p>
            <p className="text-sm text-gray-500">Quizzes Taken</p>
          </div>
          <div className="card text-center">
            <Target className="w-8 h-8 text-green-600 mx-auto mb-2" />
            <p className="text-3xl font-bold">{analytics?.average_score?.toFixed(1) || 0}%</p>
            <p className="text-sm text-gray-500">Average Score</p>
          </div>
          <div className="card text-center">
            <TrendingUp className="w-8 h-8 text-purple-600 mx-auto mb-2" />
            <p className="text-3xl font-bold">{analytics?.best_score?.toFixed(1) || 0}%</p>
            <p className="text-sm text-gray-500">Best Score</p>
          </div>
          <Link to="/student/achievements" className="card text-center hover:bg-gray-50 transition-colors block">
            <Award className="w-8 h-8 text-yellow-600 mx-auto mb-2" />
            <p className="text-3xl font-bold">{analytics?.total_badges || 0}</p>
            <p className="text-sm text-gray-500">Badges</p>
          </Link>
        </div>

        {/* Subject Performance */}
        {analytics?.subject_performance && Object.keys(analytics.subject_performance).length > 0 && (
          <div className="card">
            <h2 className="text-xl font-bold mb-4">Performance by Subject</h2>
            <div className="space-y-4">
              {Object.entries(analytics.subject_performance).map(([subject, score]) => (
                <div key={subject}>
                  <div className="flex justify-between mb-1">
                    <span className="font-medium">{subject}</span>
                    <span className="text-gray-600">{score.toFixed(1)}%</span>
                  </div>
                  <div className="w-full bg-gray-200 rounded-full h-3">
                    <div
                      className={`h-3 rounded-full ${
                        score >= 70 ? 'bg-green-500' : score >= 50 ? 'bg-yellow-500' : 'bg-red-500'
                      }`}
                      style={{ width: `${score}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Recent Results */}
        {analytics?.recent_results?.length > 0 && (
          <div className="card">
            <h2 className="text-xl font-bold mb-4">Recent Results</h2>
            <div className="space-y-3">
              {analytics.recent_results
                .filter((result) => !result.is_deleted)
                .map((result) => (
                <Link
                  key={result._id}
                  to={`/student/result/${result._id}`}
                  className="flex items-center justify-between p-4 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                >
                  <div>
                    <p className="font-medium">{result.quiz_title}</p>
                    <p className="text-sm text-gray-500">
                      {new Date(result.created_at).toLocaleDateString()}
                    </p>
                  </div>
                  <div className="text-right">
                    <p className={`text-lg font-bold ${
                      result.percentage >= 70 ? 'text-green-600' :
                      result.percentage >= 50 ? 'text-yellow-600' : 'text-red-600'
                    }`}>
                      {result.percentage.toFixed(1)}%
                    </p>
                    <p className="text-sm text-gray-500">
                      {result.obtained_marks}/{result.total_marks}
                    </p>
                  </div>
                </Link>
              ))}
            </div>
          </div>
        )}

        {analytics?.total_quizzes_taken === 0 && (
          <div className="card text-center py-12">
            <BookOpen className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500 text-lg">No quiz data yet</p>
            <p className="text-gray-400">Take some quizzes to see your analytics</p>
            <Link to="/student/quizzes" className="btn-primary mt-4 inline-block">
              Browse Quizzes
            </Link>
          </div>
        )}
      </main>
    </div>
  );
};

export default Analytics;
