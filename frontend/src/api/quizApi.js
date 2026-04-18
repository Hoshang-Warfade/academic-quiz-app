import { createApi, fetchBaseQuery } from '@reduxjs/toolkit/query/react';

const baseQuery = fetchBaseQuery({
  baseUrl: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  prepareHeaders: (headers, { getState }) => {
    const token = getState()?.auth?.token || localStorage.getItem('token');
    if (token) {
      headers.set('authorization', `Bearer ${token}`);
    }
    return headers;
  },
});

export const quizApi = createApi({
  reducerPath: 'quizApi',
  baseQuery,
  tagTypes: ['Quiz', 'Question'],
  endpoints: (builder) => ({
    // Quiz endpoints
    getQuizzes: builder.query({
      query: () => '/quizzes/',
      providesTags: ['Quiz'],
    }),
    getMyQuizzes: builder.query({
      query: () => '/quizzes/my',
      providesTags: ['Quiz'],
    }),
    getQuiz: builder.query({
      query: (id) => `/quizzes/${id}`,
      providesTags: (result, error, id) => [{ type: 'Quiz', id }],
    }),
    createQuiz: builder.mutation({
      query: (quizData) => ({
        url: '/quizzes',
        method: 'POST',
        body: quizData,
      }),
      invalidatesTags: ['Quiz'],
    }),
    updateQuiz: builder.mutation({
      query: ({ id, ...data }) => ({
        url: `/quizzes/${id}`,
        method: 'PATCH',
        body: data,
      }),
      invalidatesTags: (result, error, { id }) => [{ type: 'Quiz', id }, 'Quiz'],
    }),
    deleteQuiz: builder.mutation({
      query: (id) => ({
        url: `/quizzes/${id}`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Quiz'],
    }),
    publishQuiz: builder.mutation({
      query: (id) => ({
        url: `/quizzes/${id}/publish`,
        method: 'POST',
      }),
      invalidatesTags: (result, error, id) => [{ type: 'Quiz', id }, 'Quiz'],
    }),
    updateQuizStatus: builder.mutation({
      query: ({ id, status }) => ({
        url: `/quizzes/${id}/status?status=${status}`,
        method: 'PATCH',
      }),
      invalidatesTags: (result, error, { id }) => [{ type: 'Quiz', id }, 'Quiz'],
    }),

    // Question endpoints
    getQuestions: builder.query({
      query: (quizId) => `/questions/quiz/${quizId}`,
      providesTags: (result, error, quizId) => [{ type: 'Question', id: quizId }],
    }),
    createQuestion: builder.mutation({
      query: (questionData) => ({
        url: '/questions',
        method: 'POST',
        body: questionData,
      }),
      invalidatesTags: (result, error, { quiz_id }) => [{ type: 'Question', id: quiz_id }, 'Quiz'],
    }),
    updateQuestion: builder.mutation({
      query: ({ id, ...data }) => ({
        url: `/questions/${id}`,
        method: 'PATCH',
        body: data,
      }),
      invalidatesTags: ['Question', 'Quiz'],
    }),
    deleteAllQuestions: builder.mutation({
      query: (quizId) => ({
        url: `/questions/quiz/${quizId}`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Question', 'Quiz'],
    }),
    deleteQuestion: builder.mutation({
      query: (id) => ({
        url: `/questions/${id}`,
        method: 'DELETE',
      }),
      invalidatesTags: ['Question', 'Quiz'],
    }),
    bulkUploadQuestions: builder.mutation({
      query: ({ quizId, file }) => {
        const formData = new FormData();
        formData.append('file', file);
        return {
          url: `/questions/bulk-upload/${quizId}`,
          method: 'POST',
          body: formData,
        };
      },
      invalidatesTags: ['Question', 'Quiz'],
    }),
    getAvailableStudents: builder.query({
      query: (quizId) => `/quizzes/${quizId}/available-students`,
      providesTags: (result, error, quizId) => [{ type: 'Quiz', id: quizId }],
    }),
    assignStudents: builder.mutation({
      query: ({ quizId, studentIds, isPublic }) => ({
        url: `/quizzes/${quizId}/assign-students`,
        method: 'POST',
        body: {
          student_ids: studentIds,
          is_public: isPublic,
        },
      }),
      invalidatesTags: (result, error, { quizId }) => [{ type: 'Quiz', id: quizId }, 'Quiz'],
    }),
  }),
});

export const {
  useGetQuizzesQuery,
  useGetMyQuizzesQuery,
  useGetQuizQuery,
  useCreateQuizMutation,
  useUpdateQuizMutation,
  useDeleteQuizMutation,
  usePublishQuizMutation,
  useUpdateQuizStatusMutation,
  useGetQuestionsQuery,
  useCreateQuestionMutation,
  useUpdateQuestionMutation,
  useDeleteQuestionMutation,
  useDeleteAllQuestionsMutation,
  useBulkUploadQuestionsMutation,
  useGetAvailableStudentsQuery,
  useAssignStudentsMutation,
} = quizApi;

