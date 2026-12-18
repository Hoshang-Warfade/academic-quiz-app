import { useState } from 'react';
import {
  useApproveDescriptiveAnswerMutation,
  useEvaluateDescriptiveAnswerMutation,
  useGetDescriptiveReviewQuery,
} from '../api/attemptApi';

const statusLabels = {
  approved: 'Approved',
  overridden: 'Superseded by a dispute correction',
  unanswered: 'Unanswered',
};

function ReviewAnswer({ resultId, item }) {
  const [marks, setMarks] = useState('');
  const [message, setMessage] = useState('');
  const [evaluate, { isLoading: evaluating }] = useEvaluateDescriptiveAnswerMutation();
  const [approve, { isLoading: approving }] = useApproveDescriptiveAnswerMutation();
  const ids = { resultId, questionId: item.question_id };

  async function requestEvaluation() {
    setMessage('');
    try {
      await evaluate(ids).unwrap();
    } catch (error) {
      setMessage(typeof error?.data?.detail === 'string' ? error.data.detail : 'AI evaluation failed. You can grade manually.');
    }
  }

  async function approveMarks(event) {
    event.preventDefault();
    setMessage('');
    try {
      await approve({ ...ids, marks: Number(marks) }).unwrap();
    } catch (error) {
      setMessage(typeof error?.data?.detail === 'string' ? error.data.detail : 'Approval could not be confirmed. Retry with the same marks.');
    }
  }

  return (
    <article className="rounded-lg border border-gray-200 p-4 space-y-3">
      <h3 className="font-semibold">{item.question_text}</h3>
      <dl className="space-y-2 text-sm">
        <div><dt className="font-medium">Student answer</dt><dd className="whitespace-pre-wrap">{item.student_answer || 'No answer submitted'}</dd></div>
        <div><dt className="font-medium">Reference answer</dt><dd className="whitespace-pre-wrap">{item.reference_answer}</dd></div>
        {item.rubric && <div><dt className="font-medium">Rubric</dt><dd className="whitespace-pre-wrap">{item.rubric}</dd></div>}
      </dl>
      {item.evaluation && (
        <p className="text-sm font-medium">
          AI cosine similarity: {item.evaluation.similarity.toFixed(4)} (advisory, −1 to 1)
        </p>
      )}
      {item.status === 'pending' ? (
        <>
          {!item.evaluation && (
            <div className="space-y-2">
              <p className="text-sm text-gray-600">Requesting AI evaluation sends the reference and student answer text to Cloudflare Workers AI, an external embedding service. Manual grading is available without sending text.</p>
              <button type="button" className="btn-secondary" onClick={requestEvaluation} disabled={evaluating || approving}>
                {evaluating ? 'Requesting similarity…' : 'Send answer texts for AI evaluation'}
              </button>
            </div>
          )}
          <form className="flex flex-wrap items-end gap-3" onSubmit={approveMarks}>
            <label className="block text-sm font-medium">
              Final marks (0–{item.max_marks})
              <input className="input-field mt-1" type="number" min={0} max={item.max_marks} step={1}
                required value={marks} onChange={(event) => setMarks(event.target.value)} />
            </label>
            <button type="submit" className="btn-primary" disabled={approving || evaluating}>
              {approving ? 'Approving…' : 'Approve marks'}
            </button>
          </form>
        </>
      ) : (
        <p className="text-sm font-medium">
          {statusLabels[item.status]}{item.approval ? ` · Teacher award: ${item.approval.marks}/${item.max_marks}` : ''}
        </p>
      )}
      {message && <p role="alert" className="text-sm text-red-700">{message}</p>}
    </article>
  );
}

export default function DescriptiveReview({ resultId }) {
  const { data: items, isLoading, error } = useGetDescriptiveReviewQuery(resultId);
  if (isLoading) return <p>Loading descriptive answers…</p>;
  if (error) return <p role="alert">Descriptive review is unavailable for this result.</p>;
  if (!items?.length) return null;

  return (
    <section className="card space-y-4">
      <h2 className="text-xl font-bold">Descriptive answer review</h2>
      {items.map((item) => <ReviewAnswer key={item.question_id} resultId={resultId} item={item} />)}
    </section>
  );
}
