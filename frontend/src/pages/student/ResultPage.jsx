import { useParams, Link } from 'react-router-dom';
import { useGetResultQuery, useGetLeaderboardQuery } from '../../api/attemptApi';
import { useSelector } from 'react-redux';
import { selectCurrentUser } from '../../store/authSlice';
import BadgeDisplay from '../../components/BadgeDisplay';
import Leaderboard from '../../components/Leaderboard';
import { ArrowLeft, CheckCircle, XCircle, MinusCircle, Trophy, Clock, Target } from 'lucide-react';

const ResultPage = () => {
  const { resultId } = useParams();
  const user = useSelector(selectCurrentUser);
  const { data: result, isLoading, error } = useGetResultQuery(resultId);
  const { data: leaderboard } = useGetLeaderboardQuery(
    { quizId: result?.quiz_id, limit: 10 },
    { skip: !result?.quiz_id }
  );

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-gray-600">Loading result...</p>
      </div>
    );
  }

  if (error || !result) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-red-600">Result not found</p>
      </div>
    );
  }

  const getGrade = (percentage) => {
    if (percentage >= 90) return { letter: 'A', color: 'text-green-600' };
    if (percentage >= 80) return { letter: 'B', color: 'text-blue-600' };
    if (percentage >= 70) return { letter: 'C', color: 'text-yellow-600' };
    if (percentage >= 60) return { letter: 'D', color: 'text-orange-600' };
    return { letter: 'F', color: 'text-red-600' };
  };

  const grade = getGrade(result.percentage);
  const role = user?.role;
  const backPath = role === 'admin' ? '/admin/results' : role === 'teacher' ? '/teacher/results' : '/student';
  const backLabel = role === 'admin' || role === 'teacher' ? 'Back to Results' : 'Back to Dashboard';

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner max-w-4xl">
          <Link to={backPath} className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            {backLabel}
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">Quiz Result</h1>
          <p className="text-gray-600">{result.quiz_title}</p>
        </div>
      </header>

      <main className="page-main max-w-4xl space-y-6">
        {/* Score Card */}
        <div className="card text-center">
          <div className="mb-6">
            <div className={`text-8xl font-bold ${grade.color} mb-2`}>
              {grade.letter}
            </div>
            <div className="text-4xl font-bold text-gray-900">
              {result.percentage.toFixed(1)}%
            </div>
            <p className="text-gray-500 mt-2">
              {result.obtained_marks} / {result.total_marks} marks
            </p>
          </div>

          <div className="grid grid-cols-3 gap-4 pt-6 border-t">
            <div className="text-center">
              <div className="flex items-center justify-center gap-2 text-green-600 mb-1">
                <CheckCircle className="w-5 h-5" />
                <span className="text-2xl font-bold">{result.correct_count}</span>
              </div>
              <p className="text-sm text-gray-500">Correct</p>
            </div>
            <div className="text-center">
              <div className="flex items-center justify-center gap-2 text-red-600 mb-1">
                <XCircle className="w-5 h-5" />
                <span className="text-2xl font-bold">{result.wrong_count}</span>
              </div>
              <p className="text-sm text-gray-500">Wrong</p>
            </div>
            <div className="text-center">
              <div className="flex items-center justify-center gap-2 text-gray-600 mb-1">
                <MinusCircle className="w-5 h-5" />
                <span className="text-2xl font-bold">{result.unanswered_count}</span>
              </div>
              <p className="text-sm text-gray-500">Skipped</p>
            </div>
          </div>
        </div>

        {/* Badges */}
        {result.badges_earned?.length > 0 && (
          <div className="card">
            <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
              <Trophy className="w-6 h-6 text-yellow-500" />
              Badges Earned
            </h2>
            <BadgeDisplay badges={result.badges_earned} size="lg" />
          </div>
        )}

        {/* Leaderboard */}
        {leaderboard && (
          <Leaderboard entries={leaderboard.entries} currentUserId={user?._id} />
        )}

        {/* Question Breakdown */}
        <div className="card">
          <h2 className="text-xl font-bold mb-4">Question Breakdown</h2>
          <div className="space-y-4">
            {result.question_results?.map((qr, idx) => (
              <div
                key={qr.question_id}
                className={`p-4 rounded-lg border-2 ${
                  qr.is_correct ? 'border-green-200 bg-green-50' :
                  qr.given_answer ? 'border-red-200 bg-red-50' :
                  'border-gray-200 bg-gray-50'
                }`}
              >
                <div className="flex justify-between items-start mb-2">
                  <span className="font-medium">Question {idx + 1}</span>
                  <span className={`text-sm font-medium ${
                    qr.is_correct ? 'text-green-600' : 'text-red-600'
                  }`}>
                    {qr.marks_obtained}/{qr.marks_total}
                  </span>
                </div>
                <p className="text-gray-700 mb-2">{qr.question_text}</p>
                <div className="text-sm">
                  <p>
                    <span className="text-gray-500">Your answer: </span>
                    <span className={qr.is_correct ? 'text-green-600' : 'text-red-600'}>
                      {qr.given_answer || '(Not answered)'}
                    </span>
                  </p>
                  {!qr.is_correct && (
                    <p>
                      <span className="text-gray-500">Correct answer: </span>
                      <span className="text-green-600">{qr.correct_answer}</span>
                    </p>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </main>
    </div>
  );
};

export default ResultPage;
