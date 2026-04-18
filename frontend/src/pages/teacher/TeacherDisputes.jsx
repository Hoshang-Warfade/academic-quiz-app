import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useGetPendingDisputesQuery, useResolveDisputeMutation } from '../../api/attemptApi';
import { useGetQuizzesQuery } from '../../api/quizApi';
import { AlertCircle, CheckCircle, XCircle, Search, ChevronDown, ChevronUp, ArrowLeft } from 'lucide-react';
import { format } from 'date-fns';

const TeacherDisputes = () => {
  const navigate = useNavigate();
  const [selectedQuiz, setSelectedQuiz] = useState('');
  const [expandedDispute, setExpandedDispute] = useState(null);
  const [resolutionAction, setResolutionAction] = useState({ type: 'reject', update: 'none', bonus: 1 });

  const { data: quizzesData } = useGetQuizzesQuery({ limit: 100 });
  const quizzes = quizzesData?.quizzes || [];

  const { data: disputes, isLoading, error } = useGetPendingDisputesQuery(selectedQuiz || undefined);
  const [resolveDispute, { isLoading: isResolving }] = useResolveDisputeMutation();

  const handleResolve = async (disputeId, action, correctionType, bonusMarks) => {
    try {
      await resolveDispute({
        disputeId,
        resolution: {
          action,
          correction_type: correctionType,
          bonus_marks: Number(bonusMarks) || 0
        }
      }).unwrap();
      setExpandedDispute(null);
    } catch (err) {
      alert(err?.data?.detail || 'Failed to resolve dispute');
    }
  };

  const getTypeLabel = (type) => {
    const types = {
      'wrong_answer': 'My answer should be correct',
      'no_correct': 'No correct options exist',
      'multiple_correct': 'Multiple correct options',
      'question_wrong': 'Question itself has errors',
      'other': 'Other'
    };
    return types[type] || type;
  };

  if (isLoading) return <div className="p-8 text-center">Loading disputes...</div>;
  if (error) return <div className="p-8 text-center text-red-500">Failed to load disputes</div>;

  return (
    <div className="page-shell bg-gray-50 min-h-screen">
      <header className="page-header bg-white shadow-sm border-b">
        <div className="page-header__inner container mx-auto px-4 py-6 flex items-center gap-4">
          <button 
            onClick={() => navigate(-1)}
            className="p-2 hover:bg-gray-100 rounded-full transition-colors text-gray-600 flex-shrink-0 flex items-center justify-center border"
            aria-label="Go back"
          >
            <ArrowLeft className="w-5 h-5" />
          </button>
          <div>
            <h1 className="page-header__title text-2xl font-bold text-gray-800 m-0">Manage Disputes</h1>
            <p className="page-header__subtitle text-sm text-gray-500 mt-1">Review and resolve issues reported by students</p>
          </div>
        </div>
      </header>

      <main className="page-content container mx-auto px-4 py-8 max-w-5xl">
        {/* Filters */}
        <div className="card mb-6">
          <div className="flex flex-col md:flex-row gap-4 items-center">
            <div className="w-full md:w-1/3 relative">
              <select 
                className="input w-full"
                value={selectedQuiz}
                onChange={(e) => setSelectedQuiz(e.target.value)}
              >
                <option value="">All Quizzes</option>
                {quizzes.map(quiz => (
                  <option key={quiz._id} value={quiz._id}>{quiz.title}</option>
                ))}
              </select>
            </div>
            <div className="text-gray-500 text-sm">
              Showing {disputes?.length || 0} pending dispute(s)
            </div>
          </div>
        </div>

        {/* Disputes List */}
        {disputes?.length === 0 ? (
          <div className="card text-center py-12">
            <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4 opacity-50" />
            <h3 className="text-xl font-bold text-gray-700">All Caught Up!</h3>
            <p className="text-gray-500">There are no pending disputes to review.</p>
          </div>
        ) : (
          <div className="space-y-4">
            {disputes?.map(dispute => (
              <div key={dispute._id} className="card overflow-hidden">
                <div 
                  className={`p-4 cursor-pointer flex items-center justify-between hover:bg-gray-50 ${expandedDispute === dispute._id ? 'bg-gray-50' : ''}`}
                  onClick={() => setExpandedDispute(expandedDispute === dispute._id ? null : dispute._id)}
                >
                  <div className="flex-1">
                    <div className="flex items-center gap-2 mb-1">
                      <AlertCircle className="w-5 h-5 text-orange-500" />
                      <span className="font-bold">{dispute.quiz_title}</span>
                      <span className="text-gray-400 text-sm">•</span>
                      <span className="text-sm font-medium px-2 py-0.5 rounded-full bg-orange-100 text-orange-800">
                        {getTypeLabel(dispute.dispute_type)}
                      </span>
                    </div>
                    <p className="text-sm text-gray-600 line-clamp-1 flex gap-4">
                      <span><strong>Student:</strong> {dispute.student_name}</span>
                      <span><strong>Date:</strong> {format(new Date(dispute.created_at), 'PPp')}</span>
                    </p>
                  </div>
                  <div>
                    {expandedDispute === dispute._id ? <ChevronUp /> : <ChevronDown />}
                  </div>
                </div>

                {expandedDispute === dispute._id && (
                  <div className="p-4 border-t bg-white">
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                      
                      {/* Left Col: Details */}
                      <div>
                        <h4 className="font-bold text-gray-700 mb-2 text-sm uppercase">Question Details</h4>
                        <div className="bg-gray-50 p-3 rounded mb-4">
                          <p className="text-gray-800 font-medium mb-2">{dispute.question_text}</p>
                        </div>
                        
                        <h4 className="font-bold text-gray-700 mb-2 text-sm uppercase">Student's Explanation</h4>
                        <div className="bg-orange-50 p-3 rounded text-orange-900 border border-orange-100 italic">
                          "{dispute.reason}"
                        </div>
                      </div>

                      {/* Right Col: Resolution Action */}
                      <div className="bg-white border rounded-lg p-4 shadow-sm">
                        <h4 className="font-bold text-gray-800 mb-4 flex items-center gap-2">
                          <CheckCircle className="w-5 h-5 text-green-600" />
                          Resolve Dispute
                        </h4>
                        
                        <div className="space-y-4">
                          <div>
                            <label className="block text-sm font-medium mb-1">Teacher Action</label>
                            <select 
                              className="input w-full"
                              value={resolutionAction.type}
                              onChange={(e) => setResolutionAction({...resolutionAction, type: e.target.value})}
                            >
                              <option value="reject">Reject - Original marking stands</option>
                              <option value="accept">Accept - Student is correct/Issue exists</option>
                            </select>
                          </div>

                          {resolutionAction.type === 'accept' && (
                            <div className="animate-in fade-in slide-in-from-top-2">
                              <label className="block text-sm font-medium mb-1 text-blue-800">Global Score Correction</label>
                              <p className="text-xs text-gray-500 mb-2">How should the system fix scores for everyone?</p>
                              
                              <div className="space-y-2">
                                <label className="flex items-start gap-2 cursor-pointer p-2 border rounded hover:bg-blue-50">
                                  <input 
                                    type="radio" 
                                    name="correction" 
                                    value="none"
                                    checked={resolutionAction.update === 'none'}
                                    onChange={(e) => setResolutionAction({...resolutionAction, update: e.target.value})}
                                    className="mt-1"
                                  />
                                  <div>
                                    <p className="font-medium text-sm">No global action</p>
                                    <p className="text-xs text-gray-500">I will manually fix the question first</p>
                                  </div>
                                </label>

                                <label className="flex items-start gap-2 cursor-pointer p-2 border rounded hover:bg-blue-50">
                                  <input 
                                    type="radio" 
                                    name="correction" 
                                    value="remove"
                                    checked={resolutionAction.update === 'remove'}
                                    onChange={(e) => setResolutionAction({...resolutionAction, update: e.target.value})}
                                    className="mt-1"
                                  />
                                  <div>
                                    <p className="font-medium text-sm">Remove Question</p>
                                    <p className="text-xs text-gray-500">Deduct marks from total for everyone. (e.g. Total becomes 9 instead of 10)</p>
                                  </div>
                                </label>
                                
                                <label className="flex items-start gap-2 cursor-pointer p-2 border rounded hover:bg-blue-50">
                                  <input 
                                    type="radio" 
                                    name="correction" 
                                    value="bonus"
                                    checked={resolutionAction.update === 'bonus'}
                                    onChange={(e) => setResolutionAction({...resolutionAction, update: e.target.value})}
                                    className="mt-1"
                                  />
                                  <div className="flex-1">
                                    <p className="font-medium text-sm">Award Bonus Marks</p>
                                    <p className="text-xs text-gray-500">Give everyone full marks for this question</p>
                                    {resolutionAction.update === 'bonus' && (
                                      <div className="mt-2">
                                        <input 
                                          type="number" 
                                          min="1" 
                                          max="10" 
                                          className="input text-sm py-1 px-2 w-20"
                                          placeholder="Marks"
                                          value={resolutionAction.bonus}
                                          onChange={(e) => setResolutionAction({...resolutionAction, bonus: e.target.value})}
                                        />
                                        <span className="text-xs ml-2">Points</span>
                                      </div>
                                    )}
                                  </div>
                                </label>
                              </div>
                            </div>
                          )}

                          <button 
                            className={`w-full py-2 px-4 rounded-lg font-medium text-white shadow-sm flex justify-center items-center gap-2 mt-4 ${
                              resolutionAction.type === 'accept' ? 'bg-green-600 hover:bg-green-700' : 'bg-gray-600 hover:bg-gray-700'
                            }`}
                            disabled={isResolving}
                            onClick={() => handleResolve(
                              dispute._id, 
                              resolutionAction.type, 
                              resolutionAction.type === 'accept' && resolutionAction.update !== 'none' ? resolutionAction.update : null,
                              resolutionAction.bonus
                            )}
                          >
                            {isResolving ? 'Processing...' : resolutionAction.type === 'accept' ? 'Accept & Apply Correction' : 'Reject Dispute'}
                          </button>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </main>
    </div>
  );
};

export default TeacherDisputes;