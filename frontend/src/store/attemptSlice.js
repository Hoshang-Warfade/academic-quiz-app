import { createSlice } from '@reduxjs/toolkit';

const initialState = {
  currentAttempt: null,
  questions: [],
  answers: {},
  currentQuestionIndex: 0,
  timeRemaining: 0,
  tabSwitches: 0,
  isSubmitting: false,
};

const attemptSlice = createSlice({
  name: 'attempt',
  initialState,
  reducers: {
    startAttempt: (state, action) => {
      const { attempt_id, quiz_id, questions, time_per_question, started_at } = action.payload;
      state.currentAttempt = {
        attempt_id,
        quiz_id,
        started_at,
      };
      state.questions = questions;
      state.timeRemaining = time_per_question;
      state.currentQuestionIndex = 0;
      state.answers = {};
      state.tabSwitches = 0;
    },
    resumeAttempt: (state, action) => {
      const { attempt_id, quiz_id, questions, time_per_question, current_question_index, answers } = action.payload;
      state.currentAttempt = { attempt_id, quiz_id };
      state.questions = questions;
      state.timeRemaining = time_per_question;
      state.currentQuestionIndex = current_question_index;
      state.answers = answers || {};
    },
    setAnswer: (state, action) => {
      const { questionId, answer } = action.payload;
      state.answers[questionId] = answer;
    },
    nextQuestion: (state, action) => {
      const { timePerQuestion } = action.payload;
      if (state.currentQuestionIndex < state.questions.length - 1) {
        state.currentQuestionIndex += 1;
        state.timeRemaining = timePerQuestion;
      }
    },
    prevQuestion: (state, action) => {
      const { timePerQuestion } = action.payload;
      if (state.currentQuestionIndex > 0) {
        state.currentQuestionIndex -= 1;
        state.timeRemaining = timePerQuestion;
      }
    },
    goToQuestion: (state, action) => {
      const { index, timePerQuestion } = action.payload;
      if (index >= 0 && index < state.questions.length) {
        state.currentQuestionIndex = index;
        state.timeRemaining = timePerQuestion;
      }
    },
    decrementTime: (state) => {
      if (state.timeRemaining > 0) {
        state.timeRemaining -= 1;
      }
    },
    recordTabSwitch: (state) => {
      state.tabSwitches += 1;
    },
    setSubmitting: (state, action) => {
      state.isSubmitting = action.payload;
    },
    clearAttempt: (state) => {
      return initialState;
    },
  },
});

export const {
  startAttempt,
  resumeAttempt,
  setAnswer,
  nextQuestion,
  prevQuestion,
  goToQuestion,
  decrementTime,
  recordTabSwitch,
  setSubmitting,
  clearAttempt,
} = attemptSlice.actions;

export const selectCurrentAttempt = (state) => state.attempt.currentAttempt;
export const selectQuestions = (state) => state.attempt.questions;
export const selectAnswers = (state) => state.attempt.answers;
export const selectCurrentQuestionIndex = (state) => state.attempt.currentQuestionIndex;
export const selectTimeRemaining = (state) => state.attempt.timeRemaining;
export const selectTabSwitches = (state) => state.attempt.tabSwitches;
export const selectIsSubmitting = (state) => state.attempt.isSubmitting;

export default attemptSlice.reducer;
