import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { useGetMyResultsQuery, attemptApi } from '../../api/attemptApi';
import { selectCurrentUser } from '../../store/authSlice';
import { FileDown, Calendar, Hash, Target, Download, Loader2, ArrowLeft } from 'lucide-react';

const ReportCard = () => {
  const navigate = useNavigate();
  const { data: results, isLoading } = useGetMyResultsQuery();
  const [triggerGetResult] = attemptApi.endpoints.getResult.useLazyQuery();
  const user = useSelector(selectCurrentUser);
  const [downloadingId, setDownloadingId] = useState(null);

  if (isLoading) {
    return (
      <div className="flex h-screen items-center justify-center">
        <div className="animate-spin h-8 w-8 border-4 border-indigo-600 rounded-full border-t-transparent"></div>
      </div>
    );
  }

  // Keep all results including "Unknown" or "Deleted Quiz" for future preparation
  const validResults = results || [];

  const handleDownloadReport = async (resultSummary) => {
    try {
      setDownloadingId(resultSummary._id);
      
      // Fetch full details of the result including question breakdown
      const { data: fullResult, isError } = await triggerGetResult(resultSummary._id);

      if (isError || !fullResult) {
        throw new Error('Failed to fetch full result details');
      }

      let content = `========================================================\n`;
      content += `              REPORT CARD / SOLUTION BREAKDOWN           \n`;
      content += `========================================================\n\n`;
      content += `Student Name : ${user.name}\n`;
      content += `Quiz Title   : ${fullResult.quiz_title}\n`;
      content += `Date Taken   : ${new Date(fullResult.created_at).toLocaleString()}\n`;
      content += `Score        : ${fullResult.percentage.toFixed(1)}%\n`;
      content += `Total Marks  : ${fullResult.obtained_marks} / ${fullResult.total_marks}\n\n`;
      
      content += `--------------------------------------------------------\n`;
      content += `                QUESTIONS & SOLUTIONS                   \n`;
      content += `--------------------------------------------------------\n\n`;

      if (fullResult.question_results && fullResult.question_results.length > 0) {
        fullResult.question_results.forEach((qr, idx) => {
          content += `Q${idx + 1}. ${qr.question_text || 'No question text provided'}\n`;
          content += `Correct Answer : ${qr.correct_answer || qr.explanation || 'Not provided'}\n`;
          
          if (qr.explanation) {
            content += `Explanation    : ${qr.explanation}\n`;
          }
          content += `\n`;
        });
      } else {
         content += `No question breakdown available for this quiz attempt.\n`;
      }

      const blob = new Blob([content], { type: 'text/plain' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `Report_Card_${fullResult.quiz_title.replace(/\s+/g, '_')}_${new Date().getTime()}.txt`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      console.error(err);
      alert('Error generating report breakdown.');
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="p-6 max-w-7xl mx-auto space-y-6">
      <div className="flex items-center gap-4 bg-white p-6 rounded-xl shadow-sm border border-gray-100">
        <button
          onClick={() => navigate('/student')}
          className="p-2.5 rounded-full hover:bg-gray-100 transition-colors text-gray-500 hover:text-gray-900"
          title="Back to Dashboard"
        >
          <ArrowLeft size={24} />
        </button>
        <div>
          <h1 className="text-3xl font-bold text-gray-900 border-b-4 border-indigo-500 pb-2 inline-block">Student Report Card</h1>
          <p className="mt-2 text-gray-500">Academic summary for {user?.name}</p>
        </div>
      </div>

      <div className="bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-gray-200">
            <thead className="bg-gray-50">
              <tr>
                <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  <div className="flex items-center gap-2"><Target size={14} /> Quiz Title</div>
                </th>
                <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  <div className="flex items-center gap-2"><Calendar size={14} /> Date Taken</div>
                </th>
                <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  <div className="flex items-center gap-2"><Hash size={14} /> Score</div>
                </th>
                <th scope="col" className="px-6 py-4 text-left text-xs font-semibold text-gray-500 uppercase tracking-wider">
                  <div className="flex items-center gap-2"><FileDown size={14} /> Breakdown</div>
                </th>
              </tr>
            </thead>
            <tbody className="bg-white divide-y divide-gray-200">
              {validResults.length === 0 ? (
                <tr>
                  <td colSpan="4" className="px-6 py-12 text-center text-gray-500">
                    No valid quiz attempts found.
                  </td>
                </tr>
              ) : validResults.map((result) => (
                <tr key={result._id} className="hover:bg-gray-50 transition-colors">
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm font-medium text-gray-900">{result.quiz_title}</div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="text-sm text-gray-600">
                      {new Date(result.created_at).toLocaleDateString(undefined, {
                        year: 'numeric', month: 'short', day: 'numeric',
                        hour: '2-digit', minute: '2-digit'
                      })}
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    <div className="flex items-center">
                      <span className={`px-2.5 py-1 inline-flex text-xs leading-5 font-semibold rounded-full ${
                        result.percentage >= 80 ? 'bg-green-100 text-green-800' :
                        result.percentage >= 50 ? 'bg-yellow-100 text-yellow-800' :
                        'bg-red-100 text-red-800'
                      }`}>
                        {result.grading_status === 'pending_review' ? 'Pending review' : `${result.percentage.toFixed(1)}% (${result.obtained_marks}/${result.total_marks})`}
                      </span>
                    </div>
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {result.grading_status === 'pending_review' ? (
                      <Link className="text-indigo-700" to={`/student/result/${result._id}`}>View status</Link>
                    ) : (
                    <button
                      onClick={() => handleDownloadReport(result)}
                      disabled={downloadingId === result._id}
                      className="inline-flex items-center px-3 py-1.5 border border-transparent text-sm leading-4 font-medium rounded text-indigo-700 bg-indigo-50 hover:bg-indigo-100 transition-colors focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                      {downloadingId === result._id ? (
                        <>
                          <Loader2 size={14} className="animate-spin" /> Generating...
                        </>
                      ) : (
                        <>
                          <Download size={14} /> Solution Breakdown
                        </>
                      )}
                    </button>
                    )}

                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};

export default ReportCard;
