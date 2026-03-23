import { useEffect, useRef, useCallback } from 'react';
import { useSelector } from 'react-redux';
import { useSaveAnswerMutation } from '../api/attemptApi';
import { selectCurrentAttempt, selectAnswers, selectQuestions, selectCurrentQuestionIndex } from '../store/attemptSlice';

export const useAutoSave = (interval = 15000) => {
  const [saveAnswer] = useSaveAnswerMutation();
  const currentAttempt = useSelector(selectCurrentAttempt);
  const answers = useSelector(selectAnswers);
  const questions = useSelector(selectQuestions);
  const currentIndex = useSelector(selectCurrentQuestionIndex);

  const lastSavedRef = useRef({});
  const timeoutRef = useRef(null);

  const saveCurrentAnswer = useCallback(async () => {
    if (!currentAttempt?.attempt_id || !questions.length) return;

    const currentQuestion = questions[currentIndex];
    if (!currentQuestion) return;

    const questionId = currentQuestion._id;
    const answer = answers[questionId];

    // Only save if answer changed
    if (answer && answer !== lastSavedRef.current[questionId]) {
      try {
        await saveAnswer({
          attemptId: currentAttempt.attempt_id,
          question_id: questionId,
          answer,
          time_taken: 0,
        }).unwrap();
        lastSavedRef.current[questionId] = answer;
      } catch (error) {
        console.error('Auto-save failed:', error);
      }
    }
  }, [currentAttempt, questions, currentIndex, answers, saveAnswer]);

  // Auto-save on interval
  useEffect(() => {
    if (currentAttempt?.attempt_id) {
      timeoutRef.current = setInterval(saveCurrentAnswer, interval);
    }

    return () => {
      if (timeoutRef.current) {
        clearInterval(timeoutRef.current);
      }
    };
  }, [currentAttempt, interval, saveCurrentAnswer]);

  // Save immediately when answer changes
  useEffect(() => {
    const debounceTimer = setTimeout(saveCurrentAnswer, 2000);
    return () => clearTimeout(debounceTimer);
  }, [answers, saveCurrentAnswer]);

  return { saveCurrentAnswer };
};

export default useAutoSave;
