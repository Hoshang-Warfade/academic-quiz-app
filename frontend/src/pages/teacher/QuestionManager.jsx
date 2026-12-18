import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';


import { useGetQuizQuery, usePublishQuizMutation } from '../../api/quizApi';


const getAuthHeaders = () => ({
  Authorization: `Bearer ${localStorage.getItem('token')}`
});

const API_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

const uploadQuestionsCSV = async (quizId, file) => {
  const formData = new FormData();
  formData.append('file', file);
  const response = await fetch(`${API_URL}/questions/bulk-upload/${quizId}`, {
    method: 'POST',
    headers: { Authorization: `Bearer ${localStorage.getItem('token')}` },
    body: formData
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(typeof body.detail === 'string' ? body.detail : 'Upload failed');
  }
  return response.json();
};

const createQuestion = async (data) => {
  const response = await fetch(`${API_URL}/questions`, {
    method: 'POST',
    headers: { ...getAuthHeaders(), 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!response.ok) throw new Error('Failed to create');
  return response.json();
};

const updateQuestionApi = async (id, data) => {
  const response = await fetch(`${API_URL}/questions/${id}`, {
    method: 'PATCH',
    headers: { ...getAuthHeaders(), 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  });
  if (!response.ok) throw new Error('Failed to update');
  return response.json();
};

const deleteQuestionApi = async (id) => {
  const response = await fetch(`${API_URL}/questions/${id}`, {
    method: 'DELETE',
    headers: getAuthHeaders()
  });
  if (!response.ok) throw new Error('Failed to delete');
  return response.json();
};

const deleteAllQuestionsApi = async (quizId) => {
  const response = await fetch(`${API_URL}/questions/quiz/${quizId}`, {
    method: 'DELETE',
    headers: getAuthHeaders()
  });
  if (!response.ok) throw new Error('Failed to delete all');
  return response.json();
};

const getQuestionsApi = async (quizId) => {
  const response = await fetch(`${API_URL}/questions/quiz/${quizId}`, {
    headers: getAuthHeaders()
  });
  if (!response.ok) throw new Error('Failed to fetch');
  return response.json();
};


const DescriptiveFields = ({ value, onChange, includeMarks = false }) => (
  <div className="space-y-3">
    <label className="block text-sm font-semibold">
      Reference answer
      <textarea className="input-field mt-1" maxLength={1000} required rows={3}
        value={value.correct_answer || ''}
        onChange={(event) => onChange({ ...value, correct_answer: event.target.value })} />
    </label>
    <label className="block text-sm font-semibold">
      Evaluation rubric (optional)
      <textarea className="input-field mt-1" maxLength={1000} rows={3}
        value={value.rubric || ''}
        onChange={(event) => onChange({ ...value, rubric: event.target.value })} />
    </label>
    {includeMarks && (
      <label className="block text-sm font-semibold">
        Maximum marks
        <input className="input-field mt-1" type="number" min={1} max={10} required
          value={value.marks} onChange={(event) => onChange({ ...value, marks: event.target.valueAsNumber || '' })} />
      </label>
    )}
  </div>
);

const QuestionManager = () => {
  const { quizId } = useParams();
  const navigate = useNavigate();
  

  const [localQuestions, setLocalQuestions] = useState([]);
  const [success, setSuccess] = useState('');
  const [errorLocal, setErrorLocal] = useState('');
  const [uploadErrors, setUploadErrors] = useState([]);
  
  const [editingId, setEditingId] = useState(null);
  const [showPublishModal, setShowPublishModal] = useState(false);
  const [showDeleteModal, setShowDeleteModal] = useState({ isOpen: false, type: null, targetId: null });
  const [publishValidationErrors, setPublishValidationErrors] = useState([]);

  const { data: quiz, isLoading: isQuizLoading } = useGetQuizQuery(quizId);
  const [publishQuiz] = usePublishQuizMutation();

  const getEmptyDraft = () => ({
    text: '', type: 'mcq', options: ['', '', '', ''], correct_answer: '', marks: 1, difficulty: 'medium'
  });

  const [newQuestion, setNewQuestion] = useState(getEmptyDraft());

  const loadQuestions = useCallback(async () => {
    try {
      const q = await getQuestionsApi(quizId);
      setLocalQuestions(q || []);
      
    } catch (err) {
      console.error(err);
    }
  }, [quizId]);

  useEffect(() => { loadQuestions(); }, [loadQuestions]);

  const handleAddQuestion = async (e) => {
    e.preventDefault();
    try {
      await createQuestion({ ...newQuestion, quiz_id: quizId });
      setSuccess('Question draft saved!');
      setNewQuestion(getEmptyDraft());
      loadQuestions();
      setTimeout(() => setSuccess(''), 3000);
    } catch { setErrorLocal('Failed to add question'); }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadErrors([]);
    setErrorLocal('');
    try {
      const result = await uploadQuestionsCSV(quizId, file);
      setSuccess(`Uploaded ${result.success_count} questions. ${result.error_count} errors.`);
      setUploadErrors(result.errors);
      loadQuestions();
      setTimeout(() => setSuccess(''), 4000);
    } catch (err) { setErrorLocal(err?.response?.data?.detail || err.message || 'Failed to parse CSV'); }
    e.target.value = '';
  };

  const handleDelete = (id) => {
    setShowDeleteModal({ isOpen: true, type: 'single', targetId: id });
  };

  const handleClearAll = () => {
    setShowDeleteModal({ isOpen: true, type: 'all', targetId: null });
  };

  const confirmDelete = async () => {
    try {
      if (showDeleteModal.type === 'single') {
        await deleteQuestionApi(showDeleteModal.targetId);
        setLocalQuestions(prev => prev.filter(q => q._id !== showDeleteModal.targetId));
      } else if (showDeleteModal.type === 'all') {
        await deleteAllQuestionsApi(quizId);
        await loadQuestions();
        setSuccess('Question bank updated');
        setTimeout(() => setSuccess(''), 3000);
      }
    } catch {
      setErrorLocal(showDeleteModal.type === 'single' ? 'Failed to delete question' : 'Failed to clear questions');
    } finally {
      setShowDeleteModal({ isOpen: false, type: null, targetId: null });
    }
  };

  const isQuestionComplete = (q) => {
    if (!q.text?.trim()) return false;
    if (q.type === 'mcq') {
      if (!Array.isArray(q.options) || q.options.length < 2) return false;
      const validOptions = q.options.filter(opt => opt && opt.trim());
      if (validOptions.length < 2) return false;
      if (q.correct_answer === undefined || q.correct_answer === null || q.correct_answer === '') return false;
      if (!validOptions.includes(q.correct_answer)) return false;
    } else {
      if (q.correct_answer === undefined || q.correct_answer === null || q.correct_answer === '') return false;
    }
    return true;
  };

  const handlePublishClick = () => {
    if (!localQuestions.length) {
      setErrorLocal('Add at least one question before publishing');
      return;
    }
    const errors = [];
    localQuestions.forEach((q, index) => {
      if (!isQuestionComplete(q)) errors.push(`Question ${index + 1} is missing mandatory details or correct answer is invalid.`);
    });
    setPublishValidationErrors(errors);
    setShowPublishModal(true);
  };

  const confirmPublish = async () => {
    try {
      await publishQuiz(quizId).unwrap();
      navigate('/teacher/dashboard');
    } catch { setErrorLocal('Failed to publish quiz'); }
  };

  const InlineEditForm = ({ question }) => {
    const [editData, setEditData] = useState({ ...question });
    const saveEdit = async () => {
      try {
        await updateQuestionApi(question._id, editData);
        setEditingId(null);
        loadQuestions();
        setSuccess('Changes saved');
        setTimeout(() => setSuccess(''), 3000);
      } catch { setErrorLocal('Update failed'); }
    };
    return (
      <div className="bg-gray-50 border border-blue-200 p-4 rounded-lg mt-3 shadow-inner">
        <div className="flex justify-between items-center mb-3">
            <h4 className="font-bold text-gray-700">Edit Question Configuration</h4>
        </div>
        <label className="block text-sm font-semibold text-gray-600 mb-1">Question Text</label>
        <textarea
          className="w-full border rounded p-2 mb-3 bg-white"
          value={editData.text || ''}
          onChange={e => setEditData({...editData, text: e.target.value})}
          placeholder="e.g., What is the capital of France?"
        />
        <label className="block text-sm font-semibold text-gray-600 mb-1">Type</label>
        <div className="flex gap-2 mb-3">
            <select className="input-field w-1/3" value={editData.type} onChange={e => setEditData({ ...editData, type: e.target.value })}>
                <option value="mcq">Multiple Choice</option>
                <option value="true_false">True/False</option>
                <option value="fill_blank">Fill in the Blank</option>
                <option value="descriptive">Descriptive</option>
            </select>
        </div>
        {editData.type === 'mcq' && (
           <div className="mb-3 p-3 bg-white rounded border border-gray-200">
              <label className="block text-sm font-semibold text-gray-600 mb-2">Options & Correct Answer</label>
              {(editData.options || ['', '', '', '']).map((opt, i) => (
                  <div key={i} className="flex items-center gap-2 mb-2">
                      <span className="text-gray-400 font-mono text-sm w-4">{i + 1}.</span>
                      <input 
                        className="border rounded p-2 flex-1" 
                        value={opt} 
                        onChange={e => {
                          const newOpts = [...(editData.options || ['', '', '', ''])];
                          newOpts[i] = e.target.value;
                          setEditData({...editData, options: newOpts});
                        }} 
                        placeholder={`Option ${i+1}`}
                      />
                  </div>
              ))}
              <div className="mt-3 bg-blue-50 p-2 rounded border border-blue-100">
                  <label className="block text-sm font-semibold text-gray-700 mb-1">Correct Answer (must exactly match one option above)</label>
                  <input 
                     className="w-full border rounded p-2"
                     value={editData.correct_answer || ''}
                     onChange={e => setEditData({...editData, correct_answer: e.target.value})}
                     placeholder="Correct Answer"
                  />
              </div>
           </div>
        )}
        {editData.type === 'descriptive' && <DescriptiveFields value={editData} onChange={setEditData} />}
        {(editData.type === 'true_false' || editData.type === 'fill_blank') && (
           <div className="mb-3">
             <label className="block text-sm font-semibold text-gray-600 mb-1">Correct Answer</label>
             <input 
               className="w-full border rounded p-2"
               value={editData.correct_answer || ''}
               onChange={e => setEditData({...editData, correct_answer: e.target.value})}
               placeholder={editData.type === 'true_false' ? 'true / false' : 'Correct phrase...'}
             />
           </div>
        )}
        <div className="flex gap-4">
             <div className="w-1/2">
                <label className="block text-sm font-semibold text-gray-600 mb-1">Marks</label>
                <input 
                   type="number" min={1} max={10}
                   className="w-full border rounded p-2"
                   value={editData.marks || 1}
                   onChange={e => setEditData({...editData, marks: parseInt(e.target.value)})}
                />
             </div>
             <div className="w-1/2">
                <label className="block text-sm font-semibold text-gray-600 mb-1">Difficulty</label>
                <select 
                   className="w-full border rounded p-2"
                   value={editData.difficulty || 'medium'}
                   onChange={e => setEditData({...editData, difficulty: e.target.value})}
                >
                   <option value="easy">Easy</option><option value="medium">Medium</option><option value="hard">Hard</option>
                </select>
             </div>
        </div>
        <div className="flex justify-end gap-3 mt-4">
          <button onClick={() => setEditingId(null)} className="px-4 py-2 border rounded hover:bg-gray-100 font-medium">Cancel</button>
          <button onClick={saveEdit} className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 font-medium">Save Changes</button>
        </div>
      </div>
    );
  };

  if (isQuizLoading) return <div>Loading...</div>;

  return (
    <div className="container mx-auto p-4 max-w-7xl">
      <div className="flex justify-between items-center mb-6">
        <div>
          <h1 className="text-3xl font-bold text-gray-800">Manage Questions</h1>
          {quiz && <p className="text-gray-500 font-medium mt-1">Quiz Context: {quiz.title}</p>}
        </div>
        <div className="flex gap-4">
          <button onClick={() => navigate('/teacher/dashboard')} className="btn-secondary">Back to Dashboard</button>
          <button onClick={handlePublishClick} className="px-6 py-2 bg-green-600 hover:bg-green-700 text-white rounded-lg font-bold shadow transition-colors">Publish Quiz -{'>'}</button>
        </div>
      </div>

      {errorLocal && (<div className="bg-red-50 border-l-4 border-red-500 text-red-700 p-4 rounded-r-lg mb-6 shadow-sm"><p className="font-semibold">Error</p><p>{errorLocal}</p></div>)}
      {success && (<div className="bg-green-50 border-l-4 border-green-500 text-green-700 p-4 rounded-r-lg mb-6 shadow-sm"><p className="font-semibold">Success</p><p>{success}</p></div>)}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        <div className="lg:col-span-4 space-y-6">
          <div className="bg-white rounded-xl shadow-md p-6 border border-gray-100">
            <h2 className="text-xl font-bold mb-4 border-b pb-2">Add New Draft</h2>
            <form onSubmit={handleAddQuestion} className="space-y-4">
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-1">Type</label>
                <select className="input-field bg-gray-50" value={newQuestion.type} onChange={(e) => setNewQuestion({...newQuestion, type: e.target.value, options: e.target.value === 'mcq' ? ['', '', '', ''] : null, correct_answer: e.target.value === 'true_false' ? 'true' : ''})}>
                  <option value="mcq">Multiple Choice</option><option value="true_false">True/False</option><option value="fill_blank">Fill in the Blank</option>
                <option value="descriptive">Descriptive</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-semibold text-gray-700 mb-1">Question Text</label>
                <textarea className="input-field min-h-[100px] bg-gray-50" value={newQuestion.text} onChange={(e) => setNewQuestion({ ...newQuestion, text: e.target.value })} placeholder="Enter drafting text..." />
              </div>
              {newQuestion.type === 'descriptive' ? (
                <DescriptiveFields value={newQuestion} onChange={setNewQuestion} includeMarks />
              ) : (
                <p className="text-sm text-gray-500">Answers can be omitted for now</p>
              )}
              <button type="submit" className="w-full py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded font-bold shadow-sm transition-colors">Save to Drafts</button>
            </form>
          </div>
          <div className="bg-white rounded-xl shadow-md p-6 border border-gray-100">
              <div className="flex justify-between items-center mb-4 border-b pb-2">
                <h2 className="text-xl font-bold">Bulk CSV Upload</h2>
                <button
                  type="button"
                  onClick={() => {
                    const csvContent = "data:text/csv;charset=utf-8,text,type,options,correct_answer,marks,difficulty\nSample Question text,mcq,opt A|opt B|opt C|opt D,opt A,5,medium\n";
                    const encodedUri = encodeURI(csvContent);
                    const link = document.createElement("a");
                    link.setAttribute("href", encodedUri);
                    link.setAttribute("download", "quiz_template.csv");
                    document.body.appendChild(link);
                    link.click();
                    document.body.removeChild(link);
                  }}
                  className="text-sm font-medium text-indigo-600 hover:text-indigo-800 flex items-center gap-1 bg-indigo-50 px-3 py-1 rounded-md"
                >
                  📄 Download Template
                </button>
              </div>
            <div className="border-2 border-dashed border-indigo-200 bg-indigo-50 rounded-lg p-6 text-center hover:bg-indigo-100 transition-colors">
              <input type="file" accept=".csv" onChange={handleFileUpload} className="hidden" id="file-upload" />
              <label htmlFor="file-upload" className="cursor-pointer block">
                <span className="block text-indigo-700 font-bold mb-1">Click to browse CSV files</span>
                <span className="block text-xs text-indigo-500 mb-2">Format: text, type, options, correct_answer, marks, difficulty</span>
                <span className="inline-block px-2 py-1 bg-yellow-100 text-yellow-800 text-xs rounded-full font-medium">Up to 500 questions and 1 MiB</span>
              </label>
            </div>
            {uploadErrors.length > 0 && (
              <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-red-700" aria-label="CSV upload errors">
                {uploadErrors.map((message) => <li key={message}>{message}</li>)}
              </ul>
            )}
          </div>
        </div>

        <div className="lg:col-span-8">
          <div className="bg-white rounded-xl shadow-md p-6 border border-gray-100 min-h-[500px]">
            <div className="flex justify-between items-center mb-6 pb-2 border-b">
                <h2 className="text-2xl font-bold text-gray-800">Question Bank <span className="text-lg font-normal text-gray-500 ml-2">({localQuestions.length} Questions)</span></h2>
                {localQuestions.length > 0 && (<button onClick={handleClearAll} className="px-4 py-2 bg-red-100 text-red-700 hover:bg-red-200 rounded font-bold text-sm transition-colors">Clear All Questions</button>)}
            </div>
            <div className="space-y-4">
              {localQuestions.map((q, index) => {
                const complete = isQuestionComplete(q);
                return (
                 <div key={q._id} className={`p-5 rounded-xl border ${complete ? 'border-gray-200 bg-white' : 'border-2 border-yellow-400 bg-yellow-50'} shadow-sm transition-all`}>
                    <div className="flex justify-between items-start gap-4">
                        <div className="flex-1">
                         <div className="flex items-center gap-2 mb-2">
                             <span className={`inline-flex items-center justify-center w-8 h-8 rounded-full font-bold text-sm ${complete ? 'bg-green-100 text-green-700' : 'bg-yellow-200 text-yellow-800'}`}>Q{index + 1}</span>
                             <span className="px-2 py-0.5 bg-gray-100 text-gray-600 text-xs rounded font-medium capitalize border border-gray-200">{q.type.replace('_', ' ')}</span>
                             <span className="px-2 py-0.5 bg-blue-50 text-blue-600 text-xs rounded font-medium border border-blue-100">{q.marks} pts</span>
                         </div>
                         <p className="font-semibold text-gray-800 text-lg leading-snug">{q.text || <em className="text-gray-400 font-normal">Missing Question Text</em>}</p>
                        </div>
                        <div className="flex gap-2">
                           <button onClick={() => setEditingId(q._id)} className="px-3 py-1.5 bg-blue-50 text-blue-700 hover:bg-blue-100 rounded font-semibold text-sm transition-colors">Edit</button>
                           <button onClick={() => handleDelete(q._id)} className="px-3 py-1.5 bg-red-50 text-red-700 hover:bg-red-100 rounded font-semibold text-sm transition-colors">Delete</button>
                        </div>
                    </div>
                    {!complete && (
                       <div className="mt-3 flex items-center gap-2 text-sm text-yellow-700 bg-yellow-100/50 p-2 rounded border border-yellow-200">
                          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M8.257 3.099c.765-1.36 2.722-1.36 3.486 0l5.58 9.92c.75 1.334-.213 2.98-1.742 2.98H4.42c-1.53 0-2.493-1.646-1.743-2.98l5.58-9.92zM11 13a1 1 0 11-2 0 1 1 0 012 0zm-1-8a1 1 0 00-1 1v3a1 1 0 002 0V6a1 1 0 00-1-1z" clipRule="evenodd" /></svg>
                          <span className="font-medium">Draft Warning: Missing required details for publishing. Click Edit to review.</span>
                       </div>
                    )}
                    {editingId === q._id && (<div className="mt-4 animate-fade-in"><InlineEditForm question={q} /></div>)}
                 </div>
                );
              })}
              {localQuestions.length === 0 && (
                <div className="text-center text-gray-500 py-16 bg-gray-50 rounded-xl border-2 border-dashed border-gray-200">
                  <p className="text-lg font-medium text-gray-600">Your question bank is empty</p><p className="text-sm mt-1">Add a draft manually or upload a bulk CSV template.</p>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
      {showDeleteModal.isOpen && (
        <div className="fixed inset-0 bg-gray-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-xl max-w-sm w-full overflow-hidden p-6 text-center">
            <div className="w-16 h-16 bg-red-100 text-red-600 rounded-full flex items-center justify-center mx-auto mb-4">
              <svg xmlns="http://www.w3.org/2000/svg" className="h-8 w-8" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
            </div>
            <h3 className="text-xl font-bold text-gray-900 mb-2">
              {showDeleteModal.type === 'single' ? 'Delete Question?' : 'Delete All Questions?'}
            </h3>
            <p className="text-gray-500 mb-6 font-medium">
              {showDeleteModal.type === 'single' 
                ? 'Are you sure you want to delete this question? This action cannot be undone.'
                : 'Are you sure you want to permanently delete ALL questions in this quiz? This action cannot be undone.'}
            </p>
            <div className="flex gap-3">
              <button 
                className="flex-1 py-2.5 bg-gray-100 hover:bg-gray-200 text-gray-700 font-bold rounded-lg transition-colors"
                onClick={() => setShowDeleteModal({ isOpen: false, type: null, targetId: null })}
              >
                Cancel
              </button>
              <button 
                className="flex-1 py-2.5 bg-red-600 hover:bg-red-700 text-white font-bold rounded-lg transition-colors shadow-sm"
                onClick={confirmDelete}
              >
                Yes, Delete
              </button>
            </div>
          </div>
        </div>
      )}
      {showPublishModal && (
        <div className="fixed inset-0 bg-gray-900/60 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl shadow-2xl max-w-lg w-full overflow-hidden">
            <div className="p-6">
                <h3 className="text-2xl font-black text-gray-800 mb-2">Publish Quiz</h3>
                {publishValidationErrors.length > 0 ? (
                   <>
                     <p className="text-gray-600 mb-4">We found incomplete drafted questions. Please complete them before publishing.</p>
                     <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-6">
                        <ul className="list-disc pl-5 text-sm text-red-700 space-y-2 max-h-48 overflow-y-auto">
                           {publishValidationErrors.map((err, i) => (<li key={i} className="font-medium">{err}</li>))}
                        </ul>
                     </div>
                   </>
                ) : (<p className="text-gray-600 mb-6 text-lg">All questions have been verified! Proceed to launch and assign this quiz to your students.</p>)}
                <div className="flex gap-4">
                  <button className="flex-1 px-4 py-3 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg font-bold transition-colors" onClick={() => setShowPublishModal(false)}>
                    {publishValidationErrors.length > 0 ? 'Go Back to Edit' : 'Cancel'}
                  </button>
                  {publishValidationErrors.length === 0 && (<button className="flex-1 px-4 py-3 bg-green-600 hover:bg-green-700 text-white rounded-lg font-bold shadow-md transition-colors" onClick={confirmPublish}>Confirm Publish</button>)}
                </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default QuestionManager;
