import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  useGetQuizQuery,
  useGetQuestionsQuery,
  useCreateQuestionMutation,
  useDeleteQuestionMutation,
  usePublishQuizMutation,
  useBulkUploadQuestionsMutation,
} from '../../api/quizApi';
import { ArrowLeft, Plus, Trash2, Upload, CheckCircle, AlertCircle } from 'lucide-react';

const QuestionManager = () => {
  const { quizId } = useParams();
  const { data: quiz } = useGetQuizQuery(quizId);
  const { data: questions, refetch } = useGetQuestionsQuery(quizId);
  const [createQuestion, { isLoading: isCreating }] = useCreateQuestionMutation();
  const [deleteQuestion] = useDeleteQuestionMutation();
  const [publishQuiz, { isLoading: isPublishing }] = usePublishQuizMutation();
  const [bulkUpload, { isLoading: isUploading }] = useBulkUploadQuestionsMutation();

  const [showAddForm, setShowAddForm] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');
  const [newQuestion, setNewQuestion] = useState({
    text: '',
    type: 'mcq',
    options: ['', '', '', ''],
    correct_answer: '',
    marks: 1,
    difficulty: 'medium',
  });

  const handleAddQuestion = async (e) => {
    e.preventDefault();
    setError('');

    try {
      const questionData = {
        quiz_id: quizId,
        text: newQuestion.text,
        type: newQuestion.type,
        correct_answer: newQuestion.correct_answer,
        marks: parseInt(newQuestion.marks),
        difficulty: newQuestion.difficulty,
      };

      if (newQuestion.type === 'mcq') {
        questionData.options = newQuestion.options.filter((o) => o.trim());
      }

      await createQuestion(questionData).unwrap();
      setNewQuestion({
        text: '',
        type: 'mcq',
        options: ['', '', '', ''],
        correct_answer: '',
        marks: 1,
        difficulty: 'medium',
      });
      setShowAddForm(false);
      setSuccess('Question added successfully!');
      setTimeout(() => setSuccess(''), 3000);
    } catch (err) {
      setError(err.data?.detail || 'Failed to add question');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Delete this question?')) {
      try {
        await deleteQuestion(id).unwrap();
        refetch();
      } catch (err) {
        setError('Failed to delete question');
      }
    }
  };

  const handlePublish = async () => {
    if (!questions?.length) {
      setError('Add at least one question before publishing');
      return;
    }

    try {
      await publishQuiz(quizId).unwrap();
      setSuccess('Quiz published successfully!');
    } catch (err) {
      setError(err.data?.detail || 'Failed to publish quiz');
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const result = await bulkUpload({ quizId, file }).unwrap();
      setSuccess(`Uploaded ${result.success_count} questions. ${result.error_count} errors.`);
      refetch();
    } catch (err) {
      setError('Failed to upload CSV');
    }
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="bg-white shadow-sm">
        <div className="max-w-4xl mx-auto px-4 py-4">
          <Link to="/teacher" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <div className="flex justify-between items-center">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">{quiz?.title}</h1>
              <p className="text-gray-600">{questions?.length || 0} questions</p>
            </div>
            <div className="flex gap-2">
              <label className="btn-secondary flex items-center gap-2 cursor-pointer">
                <Upload className="w-4 h-4" />
                CSV Upload
                <input
                  type="file"
                  accept=".csv"
                  onChange={handleFileUpload}
                  className="hidden"
                />
              </label>
              {quiz?.status === 'draft' && (
                <button
                  onClick={handlePublish}
                  disabled={isPublishing}
                  className="btn-success flex items-center gap-2"
                >
                  <CheckCircle className="w-4 h-4" />
                  Publish Quiz
                </button>
              )}
            </div>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 py-8">
        {error && (
          <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-lg flex items-center gap-2 text-red-700">
            <AlertCircle className="w-5 h-5" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-lg flex items-center gap-2 text-green-700">
            <CheckCircle className="w-5 h-5" />
            <span>{success}</span>
          </div>
        )}

        {/* Add Question Button */}
        {!showAddForm && (
          <button
            onClick={() => setShowAddForm(true)}
            className="btn-primary mb-6 flex items-center gap-2"
          >
            <Plus className="w-5 h-5" />
            Add Question
          </button>
        )}

        {/* Add Question Form */}
        {showAddForm && (
          <div className="card mb-6">
            <h3 className="text-lg font-bold mb-4">Add New Question</h3>
            <form onSubmit={handleAddQuestion} className="space-y-4">
              <div>
                <label className="label">Question Text</label>
                <textarea
                  value={newQuestion.text}
                  onChange={(e) => setNewQuestion({ ...newQuestion, text: e.target.value })}
                  required
                  rows={2}
                  className="input-field"
                />
              </div>

              <div className="grid grid-cols-3 gap-4">
                <div>
                  <label className="label">Type</label>
                  <select
                    value={newQuestion.type}
                    onChange={(e) => setNewQuestion({ ...newQuestion, type: e.target.value })}
                    className="input-field"
                  >
                    <option value="mcq">Multiple Choice</option>
                    <option value="true_false">True/False</option>
                    <option value="fill_blank">Fill in Blank</option>
                  </select>
                </div>
                <div>
                  <label className="label">Marks</label>
                  <input
                    type="number"
                    value={newQuestion.marks}
                    onChange={(e) => setNewQuestion({ ...newQuestion, marks: e.target.value })}
                    min={1}
                    max={10}
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="label">Difficulty</label>
                  <select
                    value={newQuestion.difficulty}
                    onChange={(e) => setNewQuestion({ ...newQuestion, difficulty: e.target.value })}
                    className="input-field"
                  >
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>
              </div>

              {newQuestion.type === 'mcq' && (
                <div>
                  <label className="label">Options</label>
                  {newQuestion.options.map((opt, idx) => (
                    <input
                      key={idx}
                      type="text"
                      value={opt}
                      onChange={(e) => {
                        const newOpts = [...newQuestion.options];
                        newOpts[idx] = e.target.value;
                        setNewQuestion({ ...newQuestion, options: newOpts });
                      }}
                      placeholder={`Option ${idx + 1}`}
                      className="input-field mb-2"
                    />
                  ))}
                </div>
              )}

              <div>
                <label className="label">Correct Answer</label>
                {newQuestion.type === 'true_false' ? (
                  <select
                    value={newQuestion.correct_answer}
                    onChange={(e) => setNewQuestion({ ...newQuestion, correct_answer: e.target.value })}
                    required
                    className="input-field"
                  >
                    <option value="">Select...</option>
                    <option value="True">True</option>
                    <option value="False">False</option>
                  </select>
                ) : (
                  <input
                    type="text"
                    value={newQuestion.correct_answer}
                    onChange={(e) => setNewQuestion({ ...newQuestion, correct_answer: e.target.value })}
                    required
                    className="input-field"
                  />
                )}
              </div>

              <div className="flex gap-2">
                <button type="submit" disabled={isCreating} className="btn-primary">
                  {isCreating ? 'Adding...' : 'Add Question'}
                </button>
                <button type="button" onClick={() => setShowAddForm(false)} className="btn-secondary">
                  Cancel
                </button>
              </div>
            </form>
          </div>
        )}

        {/* Questions List */}
        <div className="space-y-4">
          {questions?.map((q, idx) => (
            <div key={q._id} className="card">
              <div className="flex justify-between items-start mb-2">
                <span className="text-sm font-medium text-gray-500">Question {idx + 1}</span>
                <div className="flex items-center gap-2">
                  <span className="px-2 py-1 text-xs bg-gray-100 rounded">{q.type}</span>
                  <span className="px-2 py-1 text-xs bg-blue-100 text-blue-700 rounded">{q.marks} marks</span>
                  <button
                    onClick={() => handleDelete(q._id)}
                    className="p-1 text-red-600 hover:bg-red-50 rounded"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
              <p className="font-medium mb-2">{q.text}</p>
              {q.options && (
                <div className="text-sm text-gray-600 mb-2">
                  Options: {q.options.join(', ')}
                </div>
              )}
              <p className="text-sm text-green-600">Correct: {q.correct_answer}</p>
            </div>
          ))}

          {questions?.length === 0 && (
            <div className="text-center py-12 text-gray-500">
              No questions yet. Add your first question!
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default QuestionManager;
