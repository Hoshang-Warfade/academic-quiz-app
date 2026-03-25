import { useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useDispatch } from 'react-redux';
import { useGetQuizzesQuery } from '../../api/quizApi';
import { useCheckAttemptQuery } from '../../api/attemptApi';
import { logout } from '../../store/authSlice';
import { ArrowLeft, Clock, CheckCircle, PlayCircle, BookOpen } from 'lucide-react';

const QuizCard = ({ quiz }) => {
  const navigate = useNavigate();
  const { data: attemptStatus } = useCheckAttemptQuery(quiz._id);

  const handleClick = () => {
    navigate(`/student/attempt/${quiz._id}`);
  };

  return (
    <div className="card hover:shadow-lg transition-shadow">
      <div className="flex justify-between items-start mb-4">
        <span className="px-2 py-1 text-xs font-medium bg-blue-100 text-blue-700 rounded">
          {quiz.subject}
        </span>
        {quiz.status === 'active' ? (
          <span className="px-2 py-1 text-xs font-medium bg-green-100 text-green-700 rounded flex items-center gap-1">
            <CheckCircle className="w-3 h-3" /> Active
          </span>
        ) : (
          <span className="px-2 py-1 text-xs font-medium bg-yellow-100 text-yellow-700 rounded">
            Scheduled
          </span>
        )}
      </div>

      <h3 className="text-lg font-semibold mb-2">{quiz.title}</h3>

      <div className="flex items-center gap-4 text-sm text-gray-500 mb-4">
        <span className="flex items-center gap-1">
          <BookOpen className="w-4 h-4" />
          {quiz.question_count} questions
        </span>
        <span className="flex items-center gap-1">
          <Clock className="w-4 h-4" />
          {quiz.time_per_question}s/question
        </span>
      </div>

      <button
        onClick={handleClick}
        className="btn-primary w-full flex items-center justify-center gap-2"
      >
        {attemptStatus?.has_in_progress ? (
          <>
            <PlayCircle className="w-5 h-5" />
            Resume Quiz
          </>
        ) : (
          <>
            <PlayCircle className="w-5 h-5" />
            Start Quiz
          </>
        )}
      </button>
    </div>
  );
};

const QuizList = () => {
  const dispatch = useDispatch();
  const navigate = useNavigate();
  const { data: quizzes, isLoading, error } = useGetQuizzesQuery();

  useEffect(() => {
    if (error?.status === 401) {
      dispatch(logout());
      navigate('/login', { replace: true });
    }
  }, [error, dispatch, navigate]);

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8">
          <Link to="/student" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">Available Quizzes</h1>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        {isLoading ? (
          <div className="text-center py-12">
            <p className="text-gray-500">Loading quizzes...</p>
          </div>
        ) : error ? (
          <div className="text-center py-12">
            <p className="text-red-500">Error loading quizzes</p>
          </div>
        ) : quizzes?.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {quizzes.map((quiz) => (
              <QuizCard key={quiz._id} quiz={quiz} />
            ))}
          </div>
        ) : (
          <div className="text-center py-12">
            <BookOpen className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500 text-lg">No quizzes available right now</p>
            <p className="text-gray-400">Check back later for new quizzes</p>
          </div>
        )}
      </main>
    </div>
  );
};

export default QuizList;
