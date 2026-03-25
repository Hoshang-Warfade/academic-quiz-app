import { Link } from 'react-router-dom';
import { useGetMyQuizzesQuery } from '../../api/quizApi';
import { useAuth } from '../../hooks/useAuth';
import { Plus, BookOpen, LogOut, Edit } from 'lucide-react';

const TeacherDashboard = () => {
  const { user, logout } = useAuth();
  const { data: quizzes, isLoading } = useGetMyQuizzesQuery();

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'bg-green-100 text-green-700';
      case 'scheduled':
        return 'bg-yellow-100 text-yellow-700';
      case 'completed':
        return 'bg-gray-100 text-gray-700';
      default:
        return 'bg-blue-100 text-blue-700';
    }
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Teacher Dashboard</h1>
            <p className="text-gray-600">Welcome, {user?.name}!</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {/* Quick Actions */}
        <div className="mb-8 flex flex-wrap gap-3">
          <Link to="/teacher/create" className="btn-primary inline-flex items-center gap-2">
            <Plus className="w-5 h-5" />
            Create New Quiz
          </Link>
          <Link to="/teacher/results" className="btn-secondary inline-flex items-center gap-2">
            View Results
          </Link>
        </div>

        {/* Quizzes List */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4">My Quizzes</h2>

          {isLoading ? (
            <p className="text-gray-500">Loading...</p>
          ) : quizzes?.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b">
                    <th className="text-left py-3 px-4">Title</th>
                    <th className="text-left py-3 px-4">Subject</th>
                    <th className="text-left py-3 px-4">Questions</th>
                    <th className="text-left py-3 px-4">Status</th>
                    <th className="text-left py-3 px-4">Created</th>
                    <th className="text-left py-3 px-4">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {quizzes.map((quiz) => (
                    <tr key={quiz._id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{quiz.title}</td>
                      <td className="py-3 px-4">{quiz.subject}</td>
                      <td className="py-3 px-4">{quiz.question_count}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 text-xs font-medium rounded ${getStatusColor(quiz.status)}`}>
                          {quiz.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-sm text-gray-500">
                        {new Date(quiz.created_at).toLocaleDateString()}
                      </td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <Link
                            to={`/teacher/quiz/${quiz._id}/questions`}
                            className="p-2 text-blue-600 hover:bg-blue-50 rounded"
                            title="Manage Questions"
                          >
                            <Edit className="w-4 h-4" />
                          </Link>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-center py-12">
              <BookOpen className="w-16 h-16 text-gray-300 mx-auto mb-4" />
              <p className="text-gray-500 text-lg">No quizzes yet</p>
              <p className="text-gray-400 mb-4">Create your first quiz to get started</p>
              <Link to="/teacher/create" className="btn-primary inline-flex items-center gap-2">
                <Plus className="w-5 h-5" />
                Create Quiz
              </Link>
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default TeacherDashboard;
