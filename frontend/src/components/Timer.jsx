import { Clock } from 'lucide-react';
import clsx from 'clsx';

const Timer = ({ time, isWarning = false }) => {
  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return (
    <div
      className={clsx(
        'flex items-center gap-2 px-4 py-2 rounded-lg font-mono text-lg',
        isWarning ? 'bg-red-100 text-red-700 animate-pulse' : 'bg-gray-100 text-gray-700'
      )}
    >
      <Clock className="w-5 h-5" />
      <span>{formatTime(time)}</span>
    </div>
  );
};

export default Timer;
