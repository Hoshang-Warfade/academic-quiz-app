import { Link } from 'react-router-dom';
import { useGetMyAnalyticsQuery } from '../../api/attemptApi';
import { ArrowLeft, Trophy, Zap, Flame, Rocket, Star, Lock, Award } from 'lucide-react';
import clsx from 'clsx';

const ALL_BADGES = [
  { id: 'first_attempt', name: 'First Steps', icon: Rocket, color: 'text-blue-500', bg: 'bg-blue-100', description: 'Complete your first quiz.' },
  { id: 'perfect_score', name: 'Perfect Score', icon: Trophy, color: 'text-yellow-500', bg: 'bg-yellow-100', description: 'Achieve 100% on any quiz.' },
  { id: 'high_achiever', name: 'High Achiever', icon: Star, color: 'text-green-500', bg: 'bg-green-100', description: 'Consistently score high marks across multiple quizzes.' },
  { id: 'speed_demon', name: 'Speed Demon', icon: Zap, color: 'text-purple-500', bg: 'bg-purple-100', description: 'Complete a quiz in record time with high accuracy.' },
  { id: 'streak_master', name: 'Streak Master', icon: Flame, color: 'text-orange-500', bg: 'bg-orange-100', description: 'Maintain a winning streak across diverse subjects.' },
];

const Achievements = () => {
  const { data: analytics, isLoading } = useGetMyAnalyticsQuery();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <p className="text-lg text-gray-600">Loading achievements...</p>
      </div>
    );
  }

  const earnedBadges = analytics?.badges_earned || [];
  const totalEarned = earnedBadges.length;

  return (
    <div className="page-shell">
      <header className="page-header">
        <div className="page-header__inner max-w-4xl">
          <Link to="/student" className="flex items-center gap-2 text-gray-600 hover:text-gray-900 mb-2">
            <ArrowLeft className="w-4 h-4" />
            Back to Dashboard
          </Link>
          <div className="flex items-center justify-between">
            <h1 className="text-3xl font-bold text-gray-900 flex items-center gap-3">
              <Trophy className="w-8 h-8 text-yellow-500" />
              My Achievements
            </h1>
            <div className="bg-yellow-50 text-yellow-700 px-4 py-2 rounded-full font-semibold border border-yellow-200">
              {totalEarned} / {ALL_BADGES.length} Badges Unlocked
            </div>
          </div>
        </div>
      </header>

      <main className="page-main max-w-4xl">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-6">
          {ALL_BADGES.map((badge) => {
            const isEarned = earnedBadges.includes(badge.id);
            const Icon = badge.icon;
            
            return (
              <div 
                key={badge.id} 
                className={clsx(
                  "relative p-6 rounded-2xl border transition-all duration-300 flex flex-col items-center text-center",
                  isEarned 
                    ? "bg-white border-gray-200 shadow-sm hover:shadow-md hover:-translate-y-1" 
                    : "bg-gray-50 border-gray-100 opacity-80 filter grayscale"
                )}
              >
                {!isEarned && (
                  <div className="absolute top-4 right-4 text-gray-400">
                    <Lock className="w-5 h-5" />
                  </div>
                )}
                
                <div className={clsx(
                  "w-20 h-20 rounded-full flex items-center justify-center mb-4 transition-transform duration-500",
                  isEarned ? badge.bg : "bg-gray-200",
                  isEarned && "hover:scale-110"
                )}>
                  <Icon className={clsx("w-10 h-10", isEarned ? badge.color : "text-gray-400")} />
                </div>
                
                <h3 className={clsx("font-bold text-lg mb-2", isEarned ? "text-gray-900" : "text-gray-600")}>
                  {badge.name}
                </h3>
                
                <p className="text-gray-500 text-sm leading-relaxed">
                  {badge.description}
                </p>
                
                {isEarned && (
                   <span className="mt-4 inline-flex items-center gap-1 text-xs font-semibold px-3 py-1 rounded-full bg-green-100 text-green-700">
                     <Award className="w-3 h-3" />
                     Earned
                   </span>
                )}
              </div>
            );
          })}
        </div>
        
        {totalEarned === 0 && (
          <div className="mt-8 text-center py-12 bg-white rounded-2xl border border-dashed border-gray-300">
            <Trophy className="w-16 h-16 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-600 text-lg font-medium mb-1">Your trophy case is empty</p>
            <p className="text-gray-500 mb-6">Take quizzes and perform well to start unlocking badges!</p>
            <Link to="/student/quizzes" className="btn-primary inline-flex items-center gap-2">
              <Rocket className="w-4 h-4" />
              Start a Quiz
            </Link>
          </div>
        )}
      </main>
    </div>
  );
};

export default Achievements;
