import { useState, useEffect } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useGetQuizQuery, useUpdateQuizMutation } from '../../api/quizApi';

const EditQuiz = () => {
  const { quizId } = useParams();
  const navigate = useNavigate();
  
  const { data: quiz, isLoading: isFetching } = useGetQuizQuery(quizId);
  const [updateQuiz, { isLoading }] = useUpdateQuizMutation();
  const [error, setError] = useState('');

  const [formData, setFormData] = useState({
    title: '',
    subject: '',
    description: '',
    duration_minutes: '',
    is_public: false,
    scheduled_start: '',
    scheduled_end: ''
  });

  useEffect(() => {
    if (quiz) {
      setFormData({
        title: quiz.title,
        subject: quiz.subject,
        description: quiz.description || '',
        duration_minutes: quiz.duration_minutes || '',
        is_public: quiz.is_public || false,
        scheduled_start: quiz.scheduled_start ? quiz.scheduled_start.slice(0, 16) : '',
        scheduled_end: quiz.scheduled_end ? quiz.scheduled_end.slice(0, 16) : ''
      });
    }
  }, [quiz]);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value
    }));
  };

  const getLocalMinTime = () => {
    const tzOffset = (new Date()).getTimezoneOffset() * 60000;
    return new Date(Date.now() - tzOffset).toISOString().slice(0, 16);
  };
  const minDateTime = getLocalMinTime();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const payload = {
        ...formData,
        duration_minutes: formData.duration_minutes ? parseInt(formData.duration_minutes) : null,
        scheduled_start: formData.scheduled_start ? formData.scheduled_start + ":00" : null,
        scheduled_end: formData.scheduled_end ? formData.scheduled_end + ":00" : null,
      };

      await updateQuiz({ id: quizId, ...payload }).unwrap();
      navigate('/teacher');
    } catch (err) {
      if (err.data?.detail && Array.isArray(err.data.detail)) {
        setError(err.data.detail.map(d => d.msg).join(', '));
      } else {
        setError(err.data?.detail || 'Failed to update quiz');
      }
    }
  };

  if (isFetching) return <div className="p-8 text-center text-gray-500">Loading quiz data...</div>;

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner sm:px-6 lg:px-8">
          <h1 className="text-2xl font-bold text-gray-900">Edit Quiz</h1>
          <p className="text-gray-600">Update quiz settings, duration, and schedule.</p>
        </div>
      </header>

      <main className="page-main sm:px-6 lg:px-8">
        <div className="max-w-2xl mx-auto card">
          {error && (
            <div className="mb-4 bg-red-50 border border-red-200 text-red-600 p-3 rounded">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Title *
              </label>
              <input
                type="text"
                name="title"
                value={formData.title}
                onChange={handleChange}
                required
                className="input-field"
                placeholder="e.g., Midterm Exam"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Subject *
              </label>
              <input
                type="text"
                name="subject"
                value={formData.subject}
                onChange={handleChange}
                required
                className="input-field"
                placeholder="e.g., Mathematics"
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">
                Description
              </label>
              <textarea
                name="description"
                value={formData.description}
                onChange={handleChange}
                className="input-field min-h-[100px]"
                placeholder="Description or instructions for students..."
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Duration (minutes)
                </label>
                <input
                  type="number"
                  name="duration_minutes"
                  value={formData.duration_minutes}
                  onChange={handleChange}
                  min="1"
                  className="input-field"
                  placeholder="e.g., 60"
                />
              </div>

              <div className="flex items-center pt-6">
                <label className="flex items-center gap-2 cursor-pointer">
                  <input
                    type="checkbox"
                    name="is_public"
                    checked={formData.is_public}
                    onChange={handleChange}
                    className="w-4 h-4 text-blue-600 rounded border-gray-300 focus:ring-blue-500"
                  />
                  <span className="text-sm font-medium text-gray-700">
                    Make Public
                  </span>
                </label>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Schedule Start (Optional)
                </label>
                <input
                  type="datetime-local"
                  name="scheduled_start"
                  value={formData.scheduled_start}
                  onChange={handleChange}
                  min={minDateTime}
                  className="input-field"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Schedule End (Optional)
                </label>
                <input
                  type="datetime-local"
                  name="scheduled_end"
                  value={formData.scheduled_end}
                  onChange={handleChange}
                  min={formData.scheduled_start || minDateTime}
                  className="input-field"
                />
              </div>
            </div>

            <div className="pt-4 flex justify-end gap-3">
              <button
                type="button"
                onClick={() => navigate('/teacher')}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={isLoading}
                className="btn-primary"
              >
                {isLoading ? 'Saving...' : 'Save Changes'}
              </button>
            </div>
          </form>
        </div>
      </main>
    </div>
  );
};

export default EditQuiz;
