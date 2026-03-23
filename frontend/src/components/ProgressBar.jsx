import clsx from 'clsx';

const ProgressBar = ({ current, total, showLabels = true }) => {
  const percentage = total > 0 ? (current / total) * 100 : 0;

  return (
    <div className="w-full">
      {showLabels && (
        <div className="flex justify-between text-sm text-gray-600 mb-1">
          <span>Question {current} of {total}</span>
          <span>{Math.round(percentage)}%</span>
        </div>
      )}
      <div className="w-full bg-gray-200 rounded-full h-2.5">
        <div
          className={clsx(
            'h-2.5 rounded-full transition-all duration-300',
            percentage < 50 ? 'bg-blue-600' : percentage < 80 ? 'bg-yellow-500' : 'bg-green-500'
          )}
          style={{ width: `${percentage}%` }}
        />
      </div>
    </div>
  );
};

export default ProgressBar;
