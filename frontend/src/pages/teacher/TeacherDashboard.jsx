import { Link } from 'react-router-dom';
import { useGetMyQuizzesQuery, useDeleteQuizMutation } from '../../api/quizApi';
import { useAuth } from '../../hooks/useAuth';
import { useState } from 'react';
import { Plus, BookOpen, LogOut, Edit, Trash2, Settings, AlertTriangle, Users } from 'lucide-react';
import NotificationBell from '../../components/NotificationBell';
import QuizAssignment from '../../components/QuizAssignment';

const TeacherDashboard = () => {
  const { user, logout } = useAuth();
  const { data: quizzes, isLoading } = useGetMyQuizzesQuery();
  const [deleteQuiz] = useDeleteQuizMutation();
  const [deleteConfirmDialog, setDeleteConfirmDialog] = useState({ isOpen: false, id: null });
  const [assignmentQuizId, setAssignmentQuizId] = useState(null);

  const handleDelete = (id) => {
    setDeleteConfirmDialog({ isOpen: true, id });
  };

  const handleDeleteConfirmed = async (id) => {
    try {
      await deleteQuiz(id).unwrap();
    } catch (err) {
      alert('Failed to delete quiz');
    }
  };

  const getDisplayStatus = (quiz) => {
    if (quiz.status === 'completed' || quiz.status === 'draft') {
      return { label: quiz.status, color: quiz.status === 'draft' ? 'bg-gray-100 text-gray-700' : 'bg-gray-200 text-gray-800' };
    }
    
    // Evaluate times 
    const now = new Date();
    const start = quiz.scheduled_start ? new Date(quiz.scheduled_start) : null;
    const end = quiz.scheduled_end ? new Date(quiz.scheduled_end) : null;

    if (start && now < start) {
      return { label: 'upcoming', color: 'bg-blue-100 text-blue-700' };
    } else if (end && now > end) {
      return { label: 'expired', color: 'bg-red-100 text-red-700' };
    }
    
    return { label: 'active', color: 'bg-green-100 text-green-700' };
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Teacher Dashboard</h1>
            <p className="text-gray-600">Welcome, {user?.name}!</p>
          </div>
          <div className="flex items-center gap-2">
            <NotificationBell />
            <button onClick={logout} className="btn-secondary flex items-center gap-2">
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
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
          <Link to="/teacher/disputes" className="btn-outline text-orange-600 border-orange-600 hover:bg-orange-50 inline-flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            Manage Disputes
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
                          <span className={`px-2 py-1 text-xs font-medium rounded ${getDisplayStatus(quiz).color}`}>
                            {getDisplayStatus(quiz).label}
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
                          <button
                            onClick={() => setAssignmentQuizId(quiz._id)}
                            className="p-2 text-green-600 hover:bg-green-50 rounded"
                            title="Assign Students"
                          >
                            <Users className="w-4 h-4" />
                          </button>
                          <Link
                            to={`/teacher/quiz/${quiz._id}/edit`}
                            className="p-2 text-gray-600 hover:bg-gray-200 rounded"
                            title="Edit Quiz Settings"
                          >
                            <Settings className="w-4 h-4" />
                          </Link>
                          <button
                            onClick={() => handleDelete(quiz._id)}
                            className="p-2 text-red-600 hover:bg-red-50 rounded"
                            title="Delete Quiz"
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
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
      {/* Delete Quiz Confirmation Dialog */}
      {deleteConfirmDialog?.isOpen && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-lg max-w-sm w-full p-6 shadow-xl space-y-4">
            <h3 className="text-xl font-bold text-gray-900 border-b pb-2">Delete Quiz</h3>
            <p className="text-gray-700 py-2">
              Are you sure you want to delete this quiz? This action cannot be undone.
            </p>
            <div className="flex justify-end gap-3 pt-2">
              <button 
                onClick={() => setDeleteConfirmDialog({ isOpen: false, id: null })}
                className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50 transition-colors"
              >
                Cancel
              </button>
              <button 
                onClick={() => {
                  const id = deleteConfirmDialog.id;
                  setDeleteConfirmDialog({ isOpen: false, id: null });
                  if (id) handleDeleteConfirmed(id);
                }}
                className="px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors flex items-center gap-2"
              >
                Delete
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Assign Students Modal */}
      {assignmentQuizId && (
        <QuizAssignment 
          quizId={assignmentQuizId} 
          onClose={() => setAssignmentQuizId(null)} 
        />
      )}
    </div>
  );
};

export default TeacherDashboard;
