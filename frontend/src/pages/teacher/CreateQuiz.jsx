import { useState, useMemo } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useCreateQuizMutation } from '../../api/quizApi';
import { ArrowLeft, Plus, AlertCircle } from 'lucide-react';
import QuizAssignment from '../../components/QuizAssignment';

function getLocalMinTime() {
  const tzOffset = (new Date()).getTimezoneOffset() * 60000;
  return new Date(Date.now() - tzOffset).toISOString().slice(0, 16);
}

const CreateQuiz = () => {
  const navigate = useNavigate();
  const [createQuiz, { isLoading }] = useCreateQuizMutation();
  const [error, setError] = useState('');

  const [formData, setFormData] = useState({
    title: '',
    subject: '',
    description: '',
    duration_minutes: 30,
    max_attempts: 1,
    scheduled_start: '',
    scheduled_end: '',
    shuffle_questions: true,
    shuffle_options: true,
  });

  const [showAssign, setShowAssign] = useState(false);
  const [createdQuizId, setCreatedQuizId] = useState(null);

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const minDateTime = useMemo(() => getLocalMinTime(), []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const result = await createQuiz({
        ...formData,
        duration_minutes: parseInt(formData.duration_minutes),
        max_attempts: parseInt(formData.max_attempts),
        scheduled_start: formData.scheduled_start ? formData.scheduled_start + ":00" : null,
        scheduled_end: formData.scheduled_end ? formData.scheduled_end + ":00" : null,
      }).unwrap();
      setCreatedQuizId(result._id);
      setShowAssign(true);
      // Do not navigate yet
    } catch (err) {
      setError(typeof err.data?.detail === 'string' ? err.data.detail : (Array.isArray(err.data?.detail) ? err.data.detail.map(d => d.msg).join(', ') : 'Failed to create quiz'));
    }
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner max-w-2xl">
          <Link to="/teacher" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">Create New Quiz</h1>
        </div>
      </header>

      <main className="page-main max-w-2xl">
        <div className="card">
          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700">
              <AlertCircle className="w-5 h-5" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-6">
            <div>
              <label htmlFor="title" className="label">Quiz Title *</label>
              <input
                id="title"
                name="title"
                type="text"
                value={formData.title}
                onChange={handleChange}
                required
                className="input-field"
                placeholder="e.g., Introduction to Computer Science"
              />
            </div>

            <div>
              <label htmlFor="subject" className="label">Subject *</label>
              <input
                id="subject"
                name="subject"
                type="text"
                value={formData.subject}
                onChange={handleChange}
                required
                className="input-field"
                placeholder="e.g., Computer Science"
              />
            </div>

            <div>
              <label htmlFor="description" className="label">Description</label>
              <textarea
                id="description"
                name="description"
                value={formData.description}
                onChange={handleChange}
                rows={3}
                className="input-field"
                placeholder="Brief description of the quiz..."
              />
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Duration (minutes) *
                </label>
                <input
                  type="number"
                  name="duration_minutes"
                  value={formData.duration_minutes}
                  onChange={handleChange}
                  min="1"
                  required
                  className="input-field"
                  placeholder="e.g., 60"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Max Attempts *
                </label>
                <input
                  type="number"
                  name="max_attempts"
                  value={formData.max_attempts}
                  onChange={handleChange}
                  min="1"
                  required
                  className="input-field"
                  placeholder="e.g., 1"
                />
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

            <div className="space-y-3">
              <label className="flex items-center gap-3">
                <input
                  type="checkbox"
                  name="shuffle_questions"
                  checked={formData.shuffle_questions}
                  onChange={handleChange}
                  className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span>Shuffle questions for each student</span>
              </label>

              <label className="flex items-center gap-3">
                <input
                  type="checkbox"
                  name="shuffle_options"
                  checked={formData.shuffle_options}
                  onChange={handleChange}
                  className="w-4 h-4 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span>Shuffle options for MCQ questions</span>
              </label>
            </div>

            <div className="pt-4 border-t">
              <button
                type="submit"
                disabled={isLoading}
                className="btn-primary w-full flex items-center justify-center gap-2"
              >
                {isLoading ? (
                  <span className="animate-spin">?</span>
                ) : (
                  <>
                    <Plus className="w-5 h-5" />
                    Create Quiz & Add Questions
                  </>
                )}
              </button>
            </div>
          </form>
        </div>
      </main>
      {showAssign && createdQuizId && (
        <QuizAssignment quizId={createdQuizId} onClose={() => { setShowAssign(false); navigate(`/teacher/quiz/${createdQuizId}/questions`); }} />
      )}
    </div>
  );
};

export default CreateQuiz;
