import { Trophy, Zap, Flame, Rocket, Star, Award } from 'lucide-react';
import clsx from 'clsx';

const BADGE_CONFIG = {
  perfect_score: { icon: Trophy, color: 'text-yellow-500', bg: 'bg-yellow-100' },
  speed_demon: { icon: Zap, color: 'text-purple-500', bg: 'bg-purple-100' },
  streak_master: { icon: Flame, color: 'text-orange-500', bg: 'bg-orange-100' },
  first_attempt: { icon: Rocket, color: 'text-blue-500', bg: 'bg-blue-100' },
  high_achiever: { icon: Star, color: 'text-green-500', bg: 'bg-green-100' },
};

const BADGE_NAMES = {
  perfect_score: 'Perfect Score',
  speed_demon: 'Speed Demon',
  streak_master: 'Streak Master',
  first_attempt: 'First Steps',
  high_achiever: 'High Achiever',
};

const BadgeDisplay = ({ badges = [], size = 'md' }) => {
  if (!badges.length) return null;

  const sizeClasses = {
    sm: 'w-8 h-8',
    md: 'w-12 h-12',
    lg: 'w-16 h-16',
  };

  return (
    <div className="flex flex-wrap gap-3">
      {badges.map((badge) => {
        const config = BADGE_CONFIG[badge] || { icon: Award, color: 'text-gray-500', bg: 'bg-gray-100' };
        const Icon = config.icon;

        return (
          <div
            key={badge}
            className={clsx(
              'flex flex-col items-center gap-1',
              'group relative'
            )}
          >
            <div
              className={clsx(
                sizeClasses[size],
                config.bg,
                'rounded-full flex items-center justify-center'
              )}
            >
              <Icon className={clsx(config.color, size === 'sm' ? 'w-4 h-4' : size === 'md' ? 'w-6 h-6' : 'w-8 h-8')} />
            </div>
            <span className="text-xs text-center font-medium">
              {BADGE_NAMES[badge] || badge}
            </span>
          </div>
        );
      })}
    </div>
  );
};

export default BadgeDisplay;
