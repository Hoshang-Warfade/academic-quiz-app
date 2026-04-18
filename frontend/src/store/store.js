import { configureStore } from '@reduxjs/toolkit';
import { setupListeners } from '@reduxjs/toolkit/query';
import { authApi } from '../api/authApi';
import { quizApi } from '../api/quizApi';
import { attemptApi } from '../api/attemptApi';
import { notificationApi } from '../api/notificationApi';
import authReducer from './authSlice';
import attemptReducer from './attemptSlice';

export const store = configureStore({
  reducer: {
    auth: authReducer,
    attempt: attemptReducer,
    [authApi.reducerPath]: authApi.reducer,
    [quizApi.reducerPath]: quizApi.reducer,
    [attemptApi.reducerPath]: attemptApi.reducer,
    [notificationApi.reducerPath]: notificationApi.reducer,
  },
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware().concat(
      authApi.middleware,
      quizApi.middleware,
      attemptApi.middleware,
      notificationApi.middleware
    ),
});

setupListeners(store.dispatch);

export default store;
