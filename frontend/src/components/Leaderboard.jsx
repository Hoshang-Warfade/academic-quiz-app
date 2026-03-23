import { Trophy, Medal } from 'lucide-react';
import clsx from 'clsx';

const Leaderboard = ({ entries, currentUserId }) => {
  const getRankIcon = (rank) => {
    switch (rank) {
      case 1:
        return <Trophy className="w-6 h-6 text-yellow-500" />;
      case 2:
        return <Medal className="w-6 h-6 text-gray-400" />;
      case 3:
        return <Medal className="w-6 h-6 text-amber-600" />;
      default:
        return <span className="w-6 h-6 flex items-center justify-center font-bold text-gray-500">{rank}</span>;
    }
  };

  return (
    <div className="card">
      <h3 className="text-xl font-bold mb-4">Leaderboard</h3>
      <div className="space-y-2">
        {entries?.map((entry) => (
          <div
            key={entry.student_id}
            className={clsx(
              'flex items-center justify-between p-3 rounded-lg',
              entry.student_id === currentUserId ? 'bg-blue-50 border border-blue-200' : 'bg-gray-50'
            )}
          >
            <div className="flex items-center gap-3">
              {getRankIcon(entry.rank)}
              <div>
                <p className="font-medium">{entry.student_name}</p>
                <p className="text-sm text-gray-500">
                  {entry.obtained_marks}/{entry.total_marks} marks
                </p>
              </div>
            </div>
            <div className="text-right">
              <p className="font-bold text-lg">{entry.percentage.toFixed(1)}%</p>
              <p className="text-xs text-gray-500">
                {Math.floor(entry.time_taken_total / 60)}m {entry.time_taken_total % 60}s
              </p>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default Leaderboard;
