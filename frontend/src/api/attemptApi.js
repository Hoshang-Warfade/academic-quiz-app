import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';

const baseQuery = fetchBaseQuery({
  baseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  prepareHeaders: (headers, { getState }) => {
    const token = getState().auth.token;
    if (token) {
      headers.set('authorization', `Bearer ${token}`);
    }
    return headers;
  },
});

export const attemptApi = createApi({
  reducerPath: 'attemptApi',
  baseQuery,
  tagTypes: ['Attempt', 'Result', 'Leaderboard'],
  endpoints: (builder) => ({
    // Attempt endpoints
    startAttempt: builder.mutation({
      query: (quizId) => ({
        url: '/attempts/start',
        method: 'POST',
        body: { quiz_id: quizId },
      }),
    }),
    resumeAttempt: builder.query({
      query: (quizId) => `/attempts/resume/${quizId}`,
    }),
    checkAttempt: builder.query({
      query: (quizId) => `/attempts/check/${quizId}`,
    }),
    saveAnswer: builder.mutation({
      query: ({ attemptId, ...data }) => ({
        url: `/attempts/${attemptId}/save`,
        method: 'POST',
        body: data,
      }),
    }),
    reportTabSwitch: builder.mutation({
      query: (attemptId) => ({
        url: `/attempts/${attemptId}/tab-switch`,
        method: 'POST',
      }),
    }),
    submitAttempt: builder.mutation({
      query: ({ attemptId, answers }) => ({
        url: `/attempts/${attemptId}/submit`,
        method: 'POST',
        body: answers ? { answers } : {},
      }),
      invalidatesTags: ['Result', 'Leaderboard'],
    }),

    // Result endpoints
    getMyResults: builder.query({
      query: () => '/results/my',
      providesTags: ['Result'],
    }),
    getResultsList: builder.query({
      query: () => '/results/',
      providesTags: ['Result'],
    }),
    getResult: builder.query({
      query: (resultId) => `/results/${resultId}`,
      providesTags: (result, error, id) => [{ type: 'Result', id }],
    }),
    getResultByAttempt: builder.query({
      query: (attemptId) => `/results/attempt/${attemptId}`,
    }),
    getMyAnalytics: builder.query({
      query: () => '/results/analytics',
    }),

    // Leaderboard endpoints
    getLeaderboard: builder.query({
      query: ({ quizId, limit = 10 }) => `/leaderboard/${quizId}?limit=${limit}`,
      providesTags: (result, error, { quizId }) => [{ type: 'Leaderboard', id: quizId }],
    }),
    voteDispute: builder.mutation({
      query: ({ questionId, reason }) => ({
        url: `/questions/${questionId}/vote`,
        method: 'POST',
        body: { question_id: questionId, reason },
      }),
    }),
  }),
});

export const {
  useStartAttemptMutation,
  useResumeAttemptQuery,
  useCheckAttemptQuery,
  useSaveAnswerMutation,
  useReportTabSwitchMutation,
  useSubmitAttemptMutation,
  useGetMyResultsQuery,
  useGetResultsListQuery,
  useGetResultQuery,
  useGetResultByAttemptQuery,
  useGetMyAnalyticsQuery,
  useGetLeaderboardQuery,
  useVoteDisputeMutation,
} = attemptApi;
