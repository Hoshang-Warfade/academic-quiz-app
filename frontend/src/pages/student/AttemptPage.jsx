import { useEffect, useState, useCallback, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useDispatch, useSelector } from 'react-redux';
import {
  useStartAttemptMutation,
  useCheckAttemptQuery,
  useSubmitAttemptMutation,
} from '../../api/attemptApi';
import { useGetQuizQuery } from '../../api/quizApi';
import {
  startAttempt,
  resumeAttempt,
  setAnswer,
  nextQuestion,
  prevQuestion,
  goToQuestion,
  clearAttempt,
  selectCurrentAttempt,
  selectQuestions,
  selectAnswers,
  selectCurrentQuestionIndex,
  selectTimeRemaining,
} from '../../store/attemptSlice';
import QuestionCard from '../../components/QuestionCard';
import Timer from '../../components/Timer';
import ProgressBar from '../../components/ProgressBar';
import useTimer from '../../hooks/useTimer';
import useAutoSave from '../../hooks/useAutoSave';
import useTabDetect from '../../hooks/useTabDetect';
import { AlertTriangle, ChevronLeft, ChevronRight, Send } from 'lucide-react';

const AttemptPage = () => {
  const { quizId } = useParams();
  const navigate = useNavigate();
  const dispatch = useDispatch();

  const currentAttempt = useSelector(selectCurrentAttempt);
  const questions = useSelector(selectQuestions);
  const answers = useSelector(selectAnswers);
  const currentIndex = useSelector(selectCurrentQuestionIndex);
  const timeRemaining = useSelector(selectTimeRemaining);

  const [isStarting, setIsStarting] = useState(true);
  const [showSubmitConfirm, setShowSubmitConfirm] = useState(false);
  const [submitError, setSubmitError] = useState('');
  const submittingRef = useRef(false);
  const initAttemptStartedRef = useRef(false);

  const { data: quiz } = useGetQuizQuery(quizId);
  const { data: attemptStatus, isLoading: isCheckingAttempt } = useCheckAttemptQuery(quizId, {
    skip: !quizId,
  });
  const [startAttemptMutation] = useStartAttemptMutation();
  const [submitAttemptMutation, { isLoading: isSubmitting }] = useSubmitAttemptMutation();

  const { tabSwitches, showWarning, dismissWarning } = useTabDetect();
  useAutoSave();

  const currentQuestion = questions[currentIndex];
  

  const handleSubmit = useCallback(async () => {
    if (!currentAttempt?.attempt_id || submittingRef.current) return;
    submittingRef.current = true;
    setSubmitError('');
    try {
      const result = await submitAttemptMutation({
        attemptId: currentAttempt.attempt_id,
        answers,
      }).unwrap();
      dispatch(clearAttempt());
      navigate(`/student/result/${result.result_id}`);
    } catch (error) {
      setShowSubmitConfirm(false);
      setSubmitError(typeof error?.data?.detail === 'string'
        ? error.data.detail
        : 'Submission could not be confirmed. Select Submit Quiz to retry.');
    } finally {
      submittingRef.current = false;
    }
  }, [answers, currentAttempt?.attempt_id, dispatch, navigate, submitAttemptMutation]);

  useTimer(handleSubmit, !!currentAttempt);

  // Initialize attempt
  useEffect(() => {
    const initAttempt = async () => {
      try {
        const resumeExistingAttempt = async () => {
          const response = await fetch(
            `${import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'}/attempts/resume/${quizId}`,
            {
              headers: {
                Authorization: `Bearer ${localStorage.getItem('token')}`,
              },
            }
          );

          if (!response.ok) {
            const payload = await response.json().catch(() => ({}));
            throw new Error(payload?.detail || 'Failed to resume attempt');
          }

          const data = await response.json();
          dispatch(resumeAttempt({
            attempt_id: data.attempt_id,
            quiz_id: quizId,
            questions: data.questions,
            time_remaining: data.time_remaining,
            current_question_index: data.current_question_index,
            answers: data.answers,
          }));
        };

        if (attemptStatus?.has_in_progress) {
          await resumeExistingAttempt();
        } else {
          try {
            const result = await startAttemptMutation(quizId).unwrap();
            dispatch(startAttempt({
              attempt_id: result.attempt_id,
              quiz_id: quizId,
              questions: result.questions,
              time_remaining: result.time_remaining,
              started_at: result.started_at,
            }));
          } catch (startError) {
            const detail = String(startError?.data?.detail || '').toLowerCase();
            if (detail.includes('in-progress')) {
              await resumeExistingAttempt();
            } else {
              throw startError;
            }
          }
        }
      } catch (error) {
        console.error('Failed to initialize attempt:', error);
        alert(error?.data?.detail || error?.message || 'Failed to initialize attempt. Maybe max attempts reached?');
        navigate('/student/quizzes');
      } finally {
        setIsStarting(false);
      }
    };

    if (quizId && !isCheckingAttempt && !initAttemptStartedRef.current) {
      initAttemptStartedRef.current = true;
      initAttempt();
    }

    return () => {
      dispatch(clearAttempt());
    };
  }, [quizId, attemptStatus?.has_in_progress, isCheckingAttempt, dispatch, navigate, startAttemptMutation]);

  const handleAnswerSelect = (answer) => {
    if (currentQuestion) {
      dispatch(setAnswer({ questionId: currentQuestion._id, answer }));
    }
  };

  const handleNext = () => {
    dispatch(nextQuestion());
  };

  const handlePrev = () => {
    dispatch(prevQuestion());
  };

  const handleGoTo = (index) => {
    dispatch(goToQuestion({ index }));
  };

  if (isStarting) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-gray-600">Loading quiz...</p>
      </div>
    );
  }

  if (!currentQuestion) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-gray-600">No questions available</p>
      </div>
    );
  }

  return (
    <div className="page-shell">
      {/* Tab Switch Warning */}
      {showWarning && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 max-w-md mx-4">
            <AlertTriangle className="w-12 h-12 text-yellow-500 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-center mb-2">Tab Switch Detected!</h3>
            <p className="text-gray-600 text-center mb-4">
              Leaving the quiz window is not allowed. This has been recorded.
              <br />
              <span className="font-medium text-red-600">Total switches: {tabSwitches}</span>
            </p>
            <button onClick={dismissWarning} className="btn-primary w-full">
              Continue Quiz
            </button>
          </div>
        </div>
      )}

      {/* Submit Confirmation */}
      {showSubmitConfirm && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-xl p-6 max-w-md mx-4">
            <h3 className="text-xl font-bold mb-2">Submit Quiz?</h3>
            <p className="text-gray-600 mb-4">
              You have answered {Object.values(answers).filter(answer => answer.trim()).length} out of {questions.length} questions.
              Are you sure you want to submit?
            </p>
            <div className="flex gap-3">
              <button
                onClick={() => setShowSubmitConfirm(false)}
                className="btn-secondary flex-1"
              >
                Continue Quiz
              </button>
              <button
                onClick={handleSubmit}
                disabled={isSubmitting}
                className="btn-primary flex-1"
              >
                {isSubmitting ? 'Submitting...' : 'Submit'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Header */}
      <header className="page-header sticky top-0 z-10">
        <div className="page-header__inner max-w-4xl">
          <div className="flex items-center justify-between mb-4">
            <h1 className="text-xl font-bold">{quiz?.title}</h1>
            <Timer time={timeRemaining} isWarning={timeRemaining <= 10} />
          </div>
          <ProgressBar current={currentIndex + 1} total={questions.length} />
        </div>
      </header>

      {submitError && <p className="mx-auto max-w-4xl px-4 pt-3 text-red-700" role="alert">{submitError}</p>}

      {/* Question */}
      <main className="page-main max-w-4xl">
        <QuestionCard
          question={currentQuestion}
          selectedAnswer={answers[currentQuestion._id]}
          onAnswerSelect={handleAnswerSelect}
        />

        {/* Question Navigation Dots */}
        <div className="flex flex-wrap justify-center gap-2 mt-6 mb-8">
          {questions.map((q, idx) => (
            <button
              key={q._id}
              onClick={() => handleGoTo(idx)}
              className={`w-8 h-8 rounded-full text-sm font-medium transition-colors
                ${idx === currentIndex ? 'bg-blue-600 text-white' :
                  answers[q._id] ? 'bg-green-100 text-green-700 border-2 border-green-500' :
                  'bg-gray-200 text-gray-600 hover:bg-gray-300'}`}
            >
              {idx + 1}
            </button>
          ))}
        </div>

        {/* Navigation Buttons */}
        <div className="flex justify-between items-center">
          <button
            onClick={handlePrev}
            disabled={currentIndex === 0}
            className="btn-secondary flex items-center gap-2"
          >
            <ChevronLeft className="w-4 h-4" />
            Previous
          </button>

          {currentIndex === questions.length - 1 ? (
            <button
              onClick={() => setShowSubmitConfirm(true)}
              className="btn-success flex items-center gap-2"
            >
              <Send className="w-4 h-4" />
              Submit Quiz
            </button>
          ) : (
            <button onClick={handleNext} className="btn-primary flex items-center gap-2">
              Next
              <ChevronRight className="w-4 h-4" />
            </button>
          )}
        </div>
      </main>
    </div>
  );
};

export default AttemptPage;
