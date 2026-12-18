import clsx from 'clsx';

const QuestionCard = ({ question, selectedAnswer, onAnswerSelect, showResult = false }) => {
  const { text, type, options, correct_answer, marks } = question;

  const renderOptions = () => {
    if (type === 'mcq' || type === 'true_false') {
      const displayOptions = type === 'true_false' ? ['True', 'False'] : options;

      return (
        <div className="space-y-2">
          {displayOptions?.map((option, index) => {
            const isSelected = selectedAnswer === option;
            const isCorrect = showResult && option === correct_answer;
            const isWrong = showResult && isSelected && option !== correct_answer;

            return (
              <button
                key={index}
                onClick={() => !showResult && onAnswerSelect(option)}
                disabled={showResult}
                className={clsx(
                  'w-full text-left p-4 rounded-lg border-2 transition-all',
                  !showResult && 'hover:border-blue-500 hover:bg-blue-50',
                  isSelected && !showResult && 'border-blue-500 bg-blue-50',
                  isCorrect && 'border-green-500 bg-green-50',
                  isWrong && 'border-red-500 bg-red-50',
                  !isSelected && !isCorrect && !isWrong && 'border-gray-200'
                )}
              >
                <span className="font-medium mr-2">{String.fromCharCode(65 + index)}.</span>
                {option}
              </button>
            );
          })}
        </div>
      );
    }

    if (type === 'descriptive') {
      return (
        <label className="block">
          <span className="text-sm font-medium">Your answer</span>
          <textarea
            value={selectedAnswer || ''}
            onChange={(event) => onAnswerSelect(event.target.value)}
            disabled={showResult}
            maxLength={1000}
            rows={5}
            className="input-field mt-1"
          />
          <span className="text-sm text-gray-500">{selectedAnswer?.length || 0}/1000 characters</span>
        </label>
      );
    }

    if (type === 'fill_blank') {
      return (
        <input
          type="text"
          value={selectedAnswer || ''}
          onChange={(e) => !showResult && onAnswerSelect(e.target.value)}
          disabled={showResult}
          placeholder="Type your answer..."
          className={clsx(
            'input-field',
            showResult && selectedAnswer === correct_answer && 'border-green-500 bg-green-50',
            showResult && selectedAnswer !== correct_answer && 'border-red-500 bg-red-50'
          )}
        />
      );
    }

    return null;
  };

  return (
    <div className="card">
      <div className="flex justify-between items-start mb-4">
        <span className="inline-block px-2 py-1 text-xs font-medium bg-gray-100 rounded">
          {type.replace('_', ' ').toUpperCase()}
        </span>
        <span className="text-sm text-gray-500">{marks} mark{marks > 1 ? 's' : ''}</span>
      </div>

      <p className="text-lg font-medium text-gray-800 mb-6">{text}</p>

      {renderOptions()}

      {showResult && (
        <div className="mt-4 pt-4 border-t">
          <p className="text-sm">
            <span className="font-medium">Correct Answer: </span>
            <span className="text-green-600">{correct_answer}</span>
          </p>
        </div>
      )}
    </div>
  );
};

export default QuestionCard;
