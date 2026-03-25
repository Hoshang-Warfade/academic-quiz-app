import { Link } from 'react-router-dom';
import { useGetQuizzesQuery, useUpdateQuizStatusMutation } from '../../api/quizApi';
import { useAuth } from '../../hooks/useAuth';
import { ArrowLeft, LogOut, Edit3 } from 'lucide-react';

const AdminQuizzes = () => {
  const { user, logout } = useAuth();
  const { data: quizzes = [], isLoading, isFetching, refetch } = useGetQuizzesQuery();
  const [updateQuizStatus, { isLoading: isUpdating }] = useUpdateQuizStatusMutation();

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'bg-green-100 text-green-700';
      case 'scheduled':
        return 'bg-yellow-100 text-yellow-700';
      case 'completed':
        return 'bg-gray-200 text-gray-700';
      default:
        return 'bg-blue-100 text-blue-700';
    }
  };

  const handleStatusChange = async (quizId, nextStatus) => {
    try {
      await updateQuizStatus({ id: quizId, status: nextStatus }).unwrap();
      refetch();
    } catch (error) {
      alert(error?.data?.detail || 'Failed to update quiz status');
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
            <h1 className="text-2xl font-bold text-gray-900">Quiz Management</h1>
            <p className="text-gray-600">Admin: {user?.name}</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        <div className="card overflow-x-auto">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-xl font-bold">All Quizzes</h2>
            <button type="button" className="btn-secondary text-sm" onClick={refetch} disabled={isFetching}>
              Refresh
            </button>
          </div>

          {isLoading ? (
            <p className="text-gray-500">Loading quizzes...</p>
          ) : quizzes.length === 0 ? (
            <p className="text-gray-500">No quizzes found.</p>
          ) : (
            <table className="w-full min-w-205">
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
                {quizzes.map((quiz) => {
                  const canActivate = quiz.status !== 'active';
                  return (
                    <tr key={quiz._id} className="border-b hover:bg-gray-50">
                      <td className="py-3 px-4 font-medium">{quiz.title}</td>
                      <td className="py-3 px-4">{quiz.subject}</td>
                      <td className="py-3 px-4">{quiz.question_count}</td>
                      <td className="py-3 px-4">
                        <span className={`px-2 py-1 text-xs font-medium rounded ${getStatusColor(quiz.status)}`}>
                          {quiz.status}
                        </span>
                      </td>
                      <td className="py-3 px-4 text-sm text-gray-500">{new Date(quiz.created_at).toLocaleDateString()}</td>
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            className="btn-success text-xs"
                            disabled={isUpdating}
                            onClick={() => handleStatusChange(quiz._id, canActivate ? 'active' : 'draft')}
                          >
                            {canActivate ? 'Activate' : 'Set Draft'}
                          </button>
                          <Link
                            to={`/teacher/quiz/${quiz._id}/questions`}
                            className="btn-secondary text-xs inline-flex items-center gap-1"
                            title="Manage questions"
                          >
                            <Edit3 className="w-3.5 h-3.5" />
                            Questions
                          </Link>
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

export default AdminQuizzes;
