import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useGetQuizzesQuery } from '../../api/quizApi';
import { useCheckAttemptQuery } from '../../api/attemptApi';
import { PlayCircle, Clock, CheckCircle, BookOpen, ArrowLeft } from 'lucide-react';

const QuizCard = ({ quiz }) => {
  const navigate = useNavigate();
  const { data: attemptStatus } = useCheckAttemptQuery(quiz._id);

  const now = new Date();
  const start = quiz.scheduled_start ? new Date(quiz.scheduled_start) : null;
  const end = quiz.scheduled_end ? new Date(quiz.scheduled_end) : null;

  let displayStatus = 'Active';
  let statusClass = 'bg-green-100 text-green-700';
  let canAttempt = true;

  if (start && now < start) {
    displayStatus = 'Upcoming';
    statusClass = 'bg-blue-100 text-blue-700';
    canAttempt = false;
  } else if (end && now > end) {
    displayStatus = 'Expired';
    statusClass = 'bg-gray-100 text-gray-700';
    canAttempt = false;
  } else if (end && (end - now) < 3600000 * 24) { 
    displayStatus = 'Deadline Near';
    statusClass = 'bg-orange-100 text-orange-700';
  }

  const handleClick = () => {
    if (canAttempt) navigate(`/student/attempt/${quiz._id}`);
  };

  return (
    <div className="card hover:shadow-lg transition-shadow flex flex-col h-full">
      <div className="flex justify-between items-start mb-4">
        <div>
          <h3 className="text-lg font-bold text-gray-900 mb-1">{quiz.title}</h3>
          <span className="text-sm text-gray-500 bg-gray-100 px-2 py-1 rounded">
            {quiz.subject}
          </span>
        </div>
        <span className={`px-2 py-1 text-xs font-medium rounded flex items-center gap-1 ${statusClass}`}>
          {displayStatus === 'Active' ? <CheckCircle className="w-3 h-3" /> : <Clock className="w-3 h-3" />} {displayStatus}
        </span>
      </div>

      {quiz.description && (
        <p className="text-gray-600 text-sm mb-4 flex-grow line-clamp-2">
          {quiz.description}
        </p>
      )}

      <div className="flex items-center gap-4 text-sm text-gray-500 mb-6 bg-gray-50 p-3 rounded-lg">
        <span className="flex items-center gap-1">
          <CheckCircle className="w-4 h-4" />
          {quiz.question_count} questions
        </span>
        <span className="flex items-center gap-1" title={`${quiz.duration_minutes} minutes duration`}>
          <Clock className="w-4 h-4" />
          {quiz.duration_minutes}m
        </span>
        <span className="flex items-center gap-1" title="Max Attempts">
          <PlayCircle className="w-4 h-4" />
          {quiz.max_attempts} attempt{quiz.max_attempts > 1 ? 's' : ''}
        </span>
      </div>

      <button
        onClick={handleClick}
        disabled={!canAttempt}
        className={`${canAttempt ? 'btn-primary' : 'bg-gray-300 text-gray-500 cursor-not-allowed'} px-4 py-2 rounded-lg font-medium w-full flex items-center justify-center gap-2`}
      >
        {attemptStatus?.has_in_progress ? (
          <>
            <PlayCircle className="w-5 h-5" />
            Resume Quiz
          </>
        ) : (
          <>
            <PlayCircle className="w-5 h-5" />
            {canAttempt ? 'Start Quiz' : displayStatus}
          </>
        )}
      </button>
    </div>
  );
};

const QuizList = () => {
  const navigate = useNavigate();
  const { data: quizzes, isLoading, error } = useGetQuizzesQuery();

  if (isLoading) {
    return (
      <div className="page-shell flex justify-center items-center h-64">
        <div className="animate-spin text-4xl">⟳</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="page-shell">
        <div className="bg-red-50 text-red-600 p-4 rounded-lg flex items-center gap-2">
          <span>Failed to load quizzes. Please try again later.</span>
        </div>
      </div>
    );
  }

  return (
    <div className="page-shell">
      <header className="page-header mb-8">
        <div className="page-header__inner">
          <button 
            onClick={() => navigate('/student/dashboard')}
            className="flex items-center gap-2 text-indigo-600 hover:text-indigo-800 font-medium transition-colors mb-4"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </button>
          <h1 className="text-2xl font-bold text-gray-900 mb-2">Available Quizzes</h1>
          <p className="text-gray-600">Select a quiz to start testing your knowledge.</p>
        </div>
      </header>

      <main className="page-main">
        {quizzes?.length === 0 ? (
          <div className="card text-center py-12">
            <div className="w-16 h-16 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <BookOpen className="w-8 h-8 text-gray-400" />
            </div>
            <h2 className="text-xl font-bold text-gray-900 mb-2">No Quizzes Available</h2>
            <p className="text-gray-600 mb-6">
              There are no active quizzes at the moment. Check back later!
            </p>
            <Link to="/student" className="btn-primary">
              Return to Dashboard
            </Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {quizzes?.map((quiz) => (
              <QuizCard key={quiz._id} quiz={quiz} />
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default QuizList;
