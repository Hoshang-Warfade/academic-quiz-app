import { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useCreateQuizMutation } from '../../api/quizApi';
import { ArrowLeft, Plus, AlertCircle } from 'lucide-react';

const CreateQuiz = () => {
  const navigate = useNavigate();
  const [createQuiz, { isLoading }] = useCreateQuizMutation();
  const [error, setError] = useState('');

  const [formData, setFormData] = useState({
    title: '',
    subject: '',
    description: '',
    time_per_question: 60,
    shuffle_questions: true,
    shuffle_options: true,
  });

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target;
    setFormData((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const result = await createQuiz({
        ...formData,
        time_per_question: parseInt(formData.time_per_question),
      }).unwrap();

      navigate(`/teacher/quiz/${result._id}/questions`);
    } catch (err) {
      setError(err.data?.detail || 'Failed to create quiz');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-2xl mx-auto px-4 py-4">
          <Link to="/teacher" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <h1 className="text-2xl font-bold text-gray-900">Create New Quiz</h1>
        </div>
      </header>

      <main className="max-w-2xl mx-auto px-4 py-8">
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

            <div>
              <label htmlFor="time_per_question" className="label">Time per Question (seconds)</label>
              <input
                id="time_per_question"
                name="time_per_question"
                type="number"
                value={formData.time_per_question}
                onChange={handleChange}
                min={10}
                max={600}
                className="input-field"
              />
              <p className="text-sm text-gray-500 mt-1">Between 10 and 600 seconds</p>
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
                  <span className="animate-spin">⏳</span>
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
    </div>
  );
};

export default CreateQuiz;
