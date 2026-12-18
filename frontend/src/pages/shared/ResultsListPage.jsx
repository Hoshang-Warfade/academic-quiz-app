import { Link } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { ArrowLeft, LogOut, Eye } from 'lucide-react';
import { useGetResultsListQuery } from '../../api/attemptApi';
import { selectCurrentUser } from '../../store/authSlice';
import { useAuth } from '../../hooks/useAuth';

const ResultsListPage = () => {
  const user = useSelector(selectCurrentUser);
  const { logout } = useAuth();
  const { data, isLoading, error, refetch, isFetching } = useGetResultsListQuery();

  const isAdmin = user?.role === 'admin';
  const backPath = isAdmin ? '/admin' : '/teacher';
  const detailBasePath = isAdmin ? '/admin/result' : '/teacher/result';
  const title = isAdmin ? 'Admin Results' : 'Teacher Results';

  const results = data?.results || [];

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8 flex justify-between items-center">
          <div>
            <Link to={backPath} className="inline-flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
              <ArrowLeft className="w-4 h-4" />
              Back to Dashboard
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">{title}</h1>
            <p className="text-gray-600">View quiz performance across students</p>
          </div>
          <button onClick={logout} className="btn-secondary flex items-center gap-2">
            <LogOut className="w-4 h-4" />
            Logout
          </button>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        <div className="card overflow-x-auto">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-bold">Results</h2>
            <button type="button" className="btn-secondary text-sm" onClick={refetch} disabled={isFetching}>
              Refresh
            </button>
          </div>

          {isLoading ? (
            <p className="text-gray-500">Loading results...</p>
          ) : error ? (
            <p className="text-red-600">Failed to load results.</p>
          ) : results.length === 0 ? (
            <p className="text-gray-500">No results found.</p>
          ) : (
            <table className="w-full min-w-210">
              <thead>
                <tr className="border-b">
                  <th className="text-left py-3 px-4">Quiz</th>
                  <th className="text-left py-3 px-4">Student</th>
                  <th className="text-left py-3 px-4">Score</th>
                  <th className="text-left py-3 px-4">Percentage</th>
                  <th className="text-left py-3 px-4">Submitted</th>
                  <th className="text-left py-3 px-4">Action</th>
                </tr>
              </thead>
              <tbody>
                {results.map((result) => (
                  <tr key={result._id} className="border-b hover:bg-gray-50">
                    <td className="py-3 px-4 font-medium">{result.quiz_title}</td>
                    <td className="py-3 px-4">{result.student_name}</td>
                    <td className="py-3 px-4">{result.grading_status === 'pending_review' ? 'Pending review' : `${result.obtained_marks} / ${result.total_marks}`}</td>
                    <td className="py-3 px-4 font-medium">{result.grading_status === 'pending_review' ? '?' : `${Number(result.percentage).toFixed(2)}%`}</td>
                    <td className="py-3 px-4 text-sm text-gray-500">{new Date(result.created_at).toLocaleString()}</td>
                    <td className="py-3 px-4">
                      <Link
                        to={`${detailBasePath}/${result._id}`}
                        className="btn-secondary text-xs inline-flex items-center gap-1"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </main>
    </div>
  );
};

export default ResultsListPage;
