import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useGetResultQuery, useGetLeaderboardQuery, useVoteDisputeMutation } from '../../api/attemptApi';
import { useSelector } from 'react-redux';
import { selectCurrentUser } from '../../store/authSlice';
import BadgeDisplay from '../../components/BadgeDisplay';
import Leaderboard from '../../components/Leaderboard';
import DescriptiveReview from '../../components/DescriptiveReview';
import { ArrowLeft, CheckCircle, XCircle, MinusCircle, Trophy, Clock, Target, AlertTriangle } from 'lucide-react';

const ResultPage = () => {
  const { resultId } = useParams();
  const user = useSelector(selectCurrentUser);
  const { data: result, isLoading, error, refetch } = useGetResultQuery(resultId);
  const { data: leaderboard } = useGetLeaderboardQuery(
    { quizId: result?.quiz_id, limit: 10 },
    { skip: !result?.quiz_id || result.grading_status === 'pending_review' }
  );
  
  const [voteDispute, { isLoading: isDisputing }] = useVoteDisputeMutation();
  const [disputeModalOpen, setDisputeModalOpen] = useState(false);
  const [selectedQuestion, setSelectedQuestion] = useState(null);
  const [disputeForm, setDisputeForm] = useState({
    type: 'wrong_answer',
    reason: ''
  });
  const [disputeSuccess, setDisputeSuccess] = useState('');
  const [disputeError, setDisputeError] = useState('');

  const handleOpenDispute = (question) => {
    setSelectedQuestion(question);
    setDisputeForm({ type: 'wrong_answer', reason: '' });
    setDisputeSuccess('');
    setDisputeError('');
    setDisputeModalOpen(true);
  };

  const handleSubmitDispute = async (e) => {
    e.preventDefault();
    setDisputeError('');
    setDisputeSuccess('');
    
    if (!disputeForm.reason.trim()) {
      setDisputeError('Please provide a reason');
      return;
    }
    
    try {
      await voteDispute({
        question_id: selectedQuestion.question_id,
        quiz_id: result.quiz_id,
        reason: disputeForm.reason,
        dispute_type: disputeForm.type
      }).unwrap();
      
      setDisputeSuccess('Dispute submitted successfully. The teacher will review it.');
      setTimeout(() => {
        setDisputeModalOpen(false);
      }, 2000);
    } catch (err) {
      setDisputeError(err?.data?.detail || 'Failed to submit dispute');
    }
  };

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

  const pending = result.grading_status === 'pending_review';
  const grade = pending ? null : getGrade(result.percentage);
  const role = user?.role;
  const backPath = role === 'admin' ? '/admin/results' : role === 'teacher' ? '/teacher/results' : '/student';
  const backLabel = role === 'admin' || role === 'teacher' ? 'Back to Results' : 'Back to Dashboard';

  return (
    <>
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
        {role === 'teacher' && result.descriptive_count > 0 && <DescriptiveReview resultId={resultId} />}
        {pending ? (
          <section className="card space-y-3">
            <h2 className="text-xl font-bold">Pending teacher review</h2>
            <p>{result.pending_review_count} descriptive answer(s) remaining. The final score will appear after review.</p>
            <button className="btn-secondary" type="button" onClick={refetch}>Refresh status</button>
          </section>
        ) : (<>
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
          {result.partial_count > 0 && <p className="mt-4 text-sm text-gray-600">Partial credit: {result.partial_count} question(s)</p>}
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
<div className="text-sm flex justify-between items-end">
                    <div>
                      <p>
                        <span className="text-gray-500">Your answer: </span>
                        <span className={qr.is_correct ? 'text-green-600' : 'text-red-600'}>
                          {qr.given_answer || '(Not answered)'}
                        </span>
                      </p>
                      {!qr.is_correct && qr.correct_answer && (
                        <p>
                          <span className="text-gray-500">Correct answer: </span>
                          <span className="text-green-600">{qr.correct_answer}</span>
                        </p>
                      )}
                    </div>
                    {role === 'student' && (
                      <button 
                        onClick={() => handleOpenDispute(qr)}
                        className="text-xs text-orange-600 hover:text-orange-800 flex items-center gap-1 bg-orange-50 px-2 py-1 rounded"
                      >
                        <AlertTriangle className="w-3 h-3" />
                        Report Issue
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </>)}
        </main>
      </div>

      {disputeModalOpen && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4 relative shadow-xl modal-body">
            <button 
              onClick={() => setDisputeModalOpen(false)}
              className="absolute top-2 right-2 text-gray-500 hover:text-gray-700 font-bold px-2 py-1"
            >
              &times;
            </button>
            <h2 className="text-xl font-bold mb-4">Report an Issue</h2>
            {disputeSuccess ? (
              <div className="bg-green-50 text-green-700 p-4 rounded mb-4">
                {disputeSuccess}
              </div>
            ) : (
              <form onSubmit={handleSubmitDispute}>
                <p className="text-sm mb-4 text-gray-600">
                  Question: "{selectedQuestion?.question_text}"
                </p>
                <div className="mb-4">
                  <label className="block text-sm font-medium mb-1">Issue Type</label>
                  <select 
                    className="input w-full"
                    onChange={(e) => setDisputeForm({ ...disputeForm, type: e.target.value })}
                    value={disputeForm.type}
                  >
                    <option value="wrong_answer">My answer should be correct</option>
                    <option value="no_correct">No correct options exist</option>
                    <option value="multiple_correct">Multiple correct options</option>
                    <option value="question_wrong">Question itself has errors</option>
                    <option value="other">Other</option>
                  </select>
                </div>
                <div className="mb-4">
                  <label className="block text-sm font-medium mb-1">Explanation (Reason)</label>
                  <textarea 
                    className="input w-full h-24"
                    placeholder="Provide a detailed explanation so the teacher can verify..."
                    value={disputeForm.reason}
                    onChange={(e) => setDisputeForm({ ...disputeForm, reason: e.target.value })}
                    required
                  ></textarea>
                </div>
                {disputeError && (
                  <p className="text-red-500 text-sm mb-4">{disputeError}</p>
                )}
                <div className="flex justify-end gap-2">
                  <button 
                    type="button" 
                    className="btn btn-outline"
                    onClick={() => setDisputeModalOpen(false)}
                  >
                    Cancel
                  </button>
                  <button 
                    type="submit" 
                    className="btn btn-primary bg-orange-600 hover:bg-orange-700 text-white border-0"
                    disabled={isDisputing}
                  >
                    {isDisputing ? 'Submitting...' : 'Submit Report'}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      )}
    </>
  );
};

export default ResultPage;
