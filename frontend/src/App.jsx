import { Routes, Route, Navigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectIsAuthenticated, selectUserRole } from './store/authSlice';
import ProtectedRoute from './components/ProtectedRoute';

// Auth Pages
import Login from './pages/auth/Login';
import Register from './pages/auth/Register';

// Student Pages
import StudentDashboard from './pages/student/Dashboard';
import QuizList from './pages/student/QuizList';
import AttemptPage from './pages/student/AttemptPage';
import ResultPage from './pages/student/ResultPage';
import StudentAnalytics from './pages/student/Analytics';

// Teacher Pages
import TeacherDashboard from './pages/teacher/TeacherDashboard';
import CreateQuiz from './pages/teacher/CreateQuiz';
import QuestionManager from './pages/teacher/QuestionManager';

// Admin Pages
import AdminDashboard from './pages/admin/AdminDashboard';

function App() {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const userRole = useSelector(selectUserRole);

  const getDefaultRoute = () => {
    if (!isAuthenticated) return '/login';
    switch (userRole) {
      case 'admin':
        return '/admin';
      case 'teacher':
        return '/teacher';
      default:
        return '/student';
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <Routes>
        {/* Public Routes */}
        <Route path="/login" element={!isAuthenticated ? <Login /> : <Navigate to={getDefaultRoute()} />} />
        <Route path="/register" element={!isAuthenticated ? <Register /> : <Navigate to={getDefaultRoute()} />} />

        {/* Student Routes */}
        <Route
          path="/student"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <StudentDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/quizzes"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <QuizList />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/attempt/:quizId"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <AttemptPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/result/:resultId"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <ResultPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/student/analytics"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <StudentAnalytics />
            </ProtectedRoute>
          }
        />

        {/* Teacher Routes */}
        <Route
          path="/teacher"
          element={
            <ProtectedRoute allowedRoles={['teacher', 'admin']}>
              <TeacherDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/create"
          element={
            <ProtectedRoute allowedRoles={['teacher', 'admin']}>
              <CreateQuiz />
            </ProtectedRoute>
          }
        />
        <Route
          path="/teacher/quiz/:quizId/questions"
          element={
            <ProtectedRoute allowedRoles={['teacher', 'admin']}>
              <QuestionManager />
            </ProtectedRoute>
          }
        />

        {/* Admin Routes */}
        <Route
          path="/admin"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />

        {/* Default Route */}
        <Route path="/" element={<Navigate to={getDefaultRoute()} />} />
        <Route path="*" element={<Navigate to={getDefaultRoute()} />} />
      </Routes>
    </div>
  );
}

export default App;
