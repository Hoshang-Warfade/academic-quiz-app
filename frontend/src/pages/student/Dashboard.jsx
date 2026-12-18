import { createElement } from 'react';
import { Link } from 'react-router-dom';
import { useSelector } from 'react-redux';
import { selectCurrentUser } from '../../store/authSlice';
import { useGetMyResultsQuery, useGetMyAnalyticsQuery } from '../../api/attemptApi';
import { useAuth } from '../../hooks/useAuth';
import { BookOpen, BarChart3, Trophy, LogOut, Clock, Target, ChevronRight, Flame, Star } from 'lucide-react';
import NotificationBell from '../../components/NotificationBell';

const StatCard = ({ icon, label, value, color, bg, delay }) => (
  <div
    className="stat-card"
    style={{ animationDelay: delay }}
  >
    <div className="stat-card__icon" style={{ background: bg }}>
      {createElement(icon, { size: 22, style: { color } })}
    </div>
    <div className="stat-card__body">
      <span className="stat-card__value">{value}</span>
      <span className="stat-card__label">{label}</span>
    </div>
    <div className="stat-card__glow" style={{ background: bg }} />
  </div>
);

const ScoreBar = ({ percentage = 0 }) => {
  const safePercentage = Math.max(0, Math.min(100, Number(percentage) || 0));
  const color = safePercentage >= 70 ? '#22c55e' : safePercentage >= 50 ? '#f59e0b' : '#ef4444';
  return (
    <div className="score-bar">
      <div
        className="score-bar__fill"
        style={{ width: `${safePercentage}%`, background: color }}
      />
    </div>
  );
};

const StudentDashboard = () => {
  const user = useSelector(selectCurrentUser);
  const { logout } = useAuth();
  const { data: results, isLoading: resultsLoading } = useGetMyResultsQuery();
  const { data: analytics } = useGetMyAnalyticsQuery();

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return 'Good morning';
    if (h < 17) return 'Good afternoon';
    return 'Good evening';
  };

  const averageScore = analytics?.average_score ?? 0;
  const studentFirstName = user?.name?.split(' ')[0] || 'Student';
  const focusTitle = 
    averageScore >= 80 
      ? 'Outstanding progress!'
      : averageScore >= 50
        ? 'Steady and consistent'
        : 'Time to step it up';

  const focusLabel =
    averageScore >= 80
      ? 'Excellent consistency. Keep sharpening with advanced quizzes.'
      : averageScore >= 50
        ? 'Great momentum. Focus on weaker topics to cross 80%.'
        : 'Build confidence with fundamentals and short daily practice.';

  return (
    <div className="dashboard">
      {/* Sidebar */}
      <aside className="sidebar">
        <div className="sidebar__brand">
          <div className="sidebar__logo">
            <svg width="22" height="22" viewBox="0 0 22 22" fill="none">
              <rect width="22" height="22" rx="7" fill="#6366f1"/>
              <path d="M5 11l4 4 8-8" stroke="#fff" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"/>
            </svg>
            <span>Quiz App</span>
          </div>
        </div>

        <nav className="sidebar__nav">
          <Link to="/student" className="sidebar__link sidebar__link--active">
            <BarChart3 size={18} />
            Dashboard
          </Link>
          <Link to="/student/quizzes" className="sidebar__link">
            <BookOpen size={18} />
            Quizzes
          </Link>
          <Link to="/student/analytics" className="sidebar__link">
            <Target size={18} />
            Analytics
          </Link>
          <Link to="/student/achievements" className="sidebar__link">
            <Trophy size={18} />
            Achievements
          </Link>
          <Link to="/student/report" className="sidebar__link">
            <BookOpen size={18} />
            Report Card
          </Link>
        </nav>

        <div className="sidebar__footer">
          <div className="sidebar__user">
            <div className="sidebar__avatar">
              {user?.name?.charAt(0).toUpperCase()}
            </div>
            <div className="sidebar__user-info">
              <span className="sidebar__user-name">{user?.name}</span>
              <span className="sidebar__user-role">Student</span>
            </div>
          </div>
          <button onClick={logout} className="sidebar__logout" title="Logout">
            <LogOut size={16} />
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="dashboard__main">
        <nav className="mobile-nav" aria-label="Student navigation">
          <Link to="/student" className="mobile-nav__link mobile-nav__link--active">Dashboard</Link>
          <Link to="/student/quizzes" className="mobile-nav__link">Quizzes</Link>
          <Link to="/student/analytics" className="mobile-nav__link">Analytics</Link>
          <Link to="/student/achievements" className="mobile-nav__link">Achievements</Link>
        </nav>

        {/* Top bar */}
        <header className="dashboard__header">
          <div>
            <h1 className="dashboard__greeting">{greeting()}, {studentFirstName}!</h1>
            <p className="dashboard__subtitle">Here's what's happening with your studies.</p>
          </div>
          <div className="flex items-center gap-2">
            <NotificationBell />
            <Link to="/student/quizzes" className="btn btn--primary">
              <BookOpen size={16} />
              Take a Quiz
            </Link>
          </div>
        </header>

        <section className="focus-banner" aria-label="Performance insight">
          <div className="focus-banner__left">
            <p className="focus-banner__eyebrow">Today's Focus</p>
            <h2 className="focus-banner__title">{focusTitle}</h2>
            <p className="focus-banner__desc">{focusLabel}</p>
          </div>
          <div className="focus-banner__right">
            <span className="focus-banner__score">{averageScore.toFixed(1)}%</span>
            <span className="focus-banner__score-label">Current average</span>
          </div>
        </section>

        {/* Stats Grid */}
        <div className="stats-grid">
          <StatCard icon={BookOpen} label="Quizzes Taken" value={analytics?.total_quizzes_taken ?? 0} color="#6366f1" bg="rgba(99,102,241,0.12)" delay="0ms" />
          <StatCard icon={Target} label="Average Score" value={`${analytics?.average_score?.toFixed(1) ?? 0}%`} color="#22c55e" bg="rgba(34,197,94,0.12)" delay="60ms" />
          <StatCard icon={Trophy} label="Best Score" value={`${analytics?.best_score?.toFixed(1) ?? 0}%`} color="#f59e0b" bg="rgba(245,158,11,0.12)" delay="120ms" />
          <StatCard icon={Star} label="Badges Earned" value={analytics?.total_badges ?? 0} color="#a855f7" bg="rgba(168,85,247,0.12)" delay="180ms" />
        </div>

        {/* Content Grid */}
        <div className="content-grid">
          {/* Recent Results */}
          <div className="panel">
            <div className="panel__header">
              <h2 className="panel__title">Recent Results</h2>
              <Link to="/student/analytics" className="panel__action">
                View all <ChevronRight size={14} />
              </Link>
            </div>

            {resultsLoading ? (
              <div className="loading-list">
                {[...Array(4)].map((_, i) => <div key={i} className="loading-item" />)}
              </div>
            ) : results?.length > 0 ? (
              <div className="result-list">
                {results.filter(r => !r.is_deleted).slice(0, 6).map((result, i) => (
                  <Link
                    key={result._id}
                    to={`/student/result/${result._id}`}
                    className="result-row"
                    style={{ animationDelay: `${i * 40}ms` }}
                  >
                    <div className="result-row__left">
                      <div className="result-row__icon">
                        <BookOpen size={14} />
                      </div>
                      <div>
                        <p className="result-row__title">{result.quiz_title}</p>
                        <p className="result-row__date">
                          <Clock size={11} />
                          {new Date(result.created_at).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' })}
                        </p>
                      </div>
                    </div>
                    <div className="result-row__right">
                      {result.grading_status === 'pending_review' ? (
                        <span className="result-row__marks">Pending review</span>
                      ) : (<>
                      <span className={`result-row__score ${result.percentage >= 70 ? 'result-row__score--good' : result.percentage >= 50 ? 'result-row__score--mid' : 'result-row__score--low'}`}>
                        {result.percentage.toFixed(1)}%
                      </span>
                      <span className="result-row__marks">{result.obtained_marks}/{result.total_marks}</span>
                      </>)}
                    </div>
                  </Link>
                ))}
              </div>
            ) : (
              <div className="empty-state">
                <div className="empty-state__icon"><BookOpen size={28} /></div>
                <p className="empty-state__title">No results yet</p>
                <p className="empty-state__desc">Take your first quiz to see results here</p>
                <Link to="/student/quizzes" className="btn btn--primary btn--sm">Browse Quizzes</Link>
              </div>
            )}
          </div>

          {/* Quick Actions + Progress */}
          <div className="side-panels">
            {/* Quick Actions */}
            <div className="panel">
              <div className="panel__header">
                <h2 className="panel__title">Quick Actions</h2>
              </div>
              <div className="quick-actions">
                <Link to="/student/quizzes" className="quick-action">
                  <div className="quick-action__icon quick-action__icon--blue">
                    <BookOpen size={20} />
                  </div>
                  <div>
                    <p className="quick-action__label">Take a Quiz</p>
                    <p className="quick-action__desc">Browse all available quizzes</p>
                  </div>
                  <ChevronRight size={16} className="quick-action__arrow" />
                </Link>
                <Link to="/student/analytics" className="quick-action">
                  <div className="quick-action__icon quick-action__icon--green">
                    <BarChart3 size={20} />
                  </div>
                  <div>
                    <p className="quick-action__label">My Analytics</p>
                    <p className="quick-action__desc">Track your performance</p>
                  </div>
                  <ChevronRight size={16} className="quick-action__arrow" />
                </Link>
                <Link to="/student/achievements" className="quick-action">
                  <div className="quick-action__icon quick-action__icon--amber">
                    <Trophy size={20} />
                  </div>
                  <div>
                    <p className="quick-action__label">Achievements</p>
                    <p className="quick-action__desc">View earned badges</p>
                  </div>
                  <ChevronRight size={16} className="quick-action__arrow" />
                </Link>
              </div>
            </div>

            <div className="panel performance-panel">
              <div className="panel__header">
                <h2 className="panel__title">Performance Trend</h2>
              </div>
              <p className="performance-panel__copy">
                Maintain at least <strong>70%</strong> for solid academic progress.
              </p>
              <ScoreBar percentage={averageScore} />
              <div className="performance-panel__meta">
                <span>Current: {averageScore.toFixed(1)}%</span>
                <span>Target: 70%</span>
              </div>
            </div>

            {/* Streak / Motivation */}
            <div className="panel streak-panel">
              <div className="streak-panel__icon">
                <Flame size={28} />
              </div>
              <div className="streak-panel__body">
                <p className="streak-panel__number">{analytics?.total_quizzes_taken ?? 0}</p>
                <p className="streak-panel__label">Total quizzes completed</p>
                <p className="streak-panel__sub">Keep it up — you're on a roll!</p>
              </div>
            </div>
          </div>
        </div>
      </main>

      <style>{`
        .dashboard {
          display: flex;
          min-height: 100vh;
          background: #f4f7fb;
          font-family: 'DM Sans', sans-serif;
          color: #0f172a;
        }

        /* ── Sidebar ── */
        .sidebar {
          width: 230px;
          flex-shrink: 0;
          background: #ffffff;
          border-right: 1px solid #e2e8f0;
          display: flex;
          flex-direction: column;
          padding: 24px 16px;
          position: sticky;
          top: 0;
          height: 100vh;
          overflow-y: auto;
        }
        .sidebar__brand { margin-bottom: 36px; padding: 0 4px; }
        .sidebar__logo {
          display: flex;
          align-items: center;
          gap: 10px;
          font-family: 'Syne', sans-serif;
          font-weight: 700;
          font-size: 17px;
          color: #111827;
        }
        .sidebar__nav {
          display: flex;
          flex-direction: column;
          gap: 2px;
          flex: 1;
        }
        .sidebar__link {
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 10px 12px;
          border-radius: 10px;
          text-decoration: none;
          color: #475569;
          font-size: 14px;
          font-weight: 500;
          transition: all 0.18s;
        }
        .sidebar__link:hover { background: #f1f5f9; color: #0f172a; }
        .sidebar__link--active { background: rgba(99,102,241,0.12); color: #4f46e5; }
        .sidebar__link--active svg { color: #4f46e5; }
        .sidebar__footer {
          display: flex;
          align-items: center;
          gap: 10px;
          padding: 12px 8px;
          border-top: 1px solid #e2e8f0;
          margin-top: 8px;
        }
        .sidebar__avatar {
          width: 34px;
          height: 34px;
          border-radius: 50%;
          background: linear-gradient(135deg, #6366f1, #a855f7);
          display: flex;
          align-items: center;
          justify-content: center;
          font-weight: 700;
          font-size: 14px;
          color: #fff;
          flex-shrink: 0;
        }
        .sidebar__user { display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0; }
        .sidebar__user-info { display: flex; flex-direction: column; min-width: 0; }
        .sidebar__user-name { font-size: 13px; font-weight: 600; color: #0f172a; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
        .sidebar__user-role { font-size: 11px; color: #64748b; }
        .sidebar__logout {
          background: none;
          border: none;
          color: #6b7280;
          cursor: pointer;
          padding: 6px;
          border-radius: 8px;
          display: flex;
          transition: all 0.15s;
        }
        .sidebar__logout:hover { background: rgba(239,68,68,0.1); color: #ef4444; }

        /* ── Main ── */
        .dashboard__main {
          flex: 1;
          padding: 32px 36px;
          overflow-y: auto;
          min-width: 0;
        }
        .mobile-nav {
          display: none;
          margin-bottom: 14px;
          background: #ffffff;
          border: 1px solid #e2e8f0;
          border-radius: 12px;
          padding: 6px;
          gap: 6px;
        }
        .mobile-nav__link {
          flex: 1;
          text-align: center;
          text-decoration: none;
          color: #64748b;
          font-size: 12px;
          font-weight: 600;
          padding: 8px 10px;
          border-radius: 8px;
        }
        .mobile-nav__link--active {
          background: rgba(99,102,241,0.18);
          color: #c7d2fe;
        }
        .dashboard__header {
          display: flex;
          align-items: flex-start;
          justify-content: space-between;
          margin-bottom: 32px;
        }
        .dashboard__greeting {
          font-family: 'Syne', sans-serif;
          font-size: 26px;
          font-weight: 700;
          color: #0f172a;
          line-height: 1.2;
          margin: 0 0 6px;
        }
        .dashboard__subtitle { font-size: 14px; color: #64748b; margin: 0; }
        .focus-banner {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 20px;
          margin-bottom: 24px;
          padding: 22px 24px;
          border-radius: 18px;
          border: 1px solid rgba(99,102,241,0.24);
          background: radial-gradient(circle at top right, rgba(99,102,241,0.16), #ffffff 55%);
        }
        .focus-banner__eyebrow {
          margin: 0 0 4px;
          text-transform: uppercase;
          letter-spacing: 0.06em;
          font-size: 11px;
          color: #6366f1;
          font-weight: 700;
        }
        .focus-banner__title {
          margin: 0 0 5px;
          font-family: 'Syne', sans-serif;
          font-size: 21px;
          color: #1e293b;
          font-weight: 800;
        }
        .focus-banner__desc {
          margin: 0;
          font-size: 13px;
          color: #475569;
          max-width: 560px;
        }
        .focus-banner__right {
          display: flex;
          flex-direction: column;
          align-items: flex-end;
          gap: 2px;
        }
        .focus-banner__score {
          font-family: 'Syne', sans-serif;
          font-size: 36px;
          line-height: 1;
          font-weight: 800;
          color: #0f172a;
        }
        .focus-banner__score-label {
          font-size: 12px;
          color: #818cf8;
        }

        /* ── Buttons ── */
        .btn {
          display: inline-flex;
          align-items: center;
          gap: 7px;
          padding: 9px 18px;
          border-radius: 10px;
          font-size: 14px;
          font-weight: 600;
          border: none;
          cursor: pointer;
          text-decoration: none;
          transition: all 0.18s;
        }
        .btn--primary { background: #6366f1; color: #fff; }
        .btn--primary:hover { background: #4f46e5; transform: translateY(-1px); box-shadow: 0 6px 20px rgba(99,102,241,0.35); }
        .btn--sm { padding: 7px 14px; font-size: 13px; }

        /* ── Stats Grid ── */
        .stats-grid {
          display: grid;
          grid-template-columns: repeat(4, 1fr);
          gap: 16px;
          margin-bottom: 28px;
        }
        .stat-card {
          position: relative;
          background: #ffffff;
          border: 1px solid #e2e8f0;
          border-radius: 16px;
          padding: 20px;
          display: flex;
          align-items: center;
          gap: 16px;
          overflow: hidden;
          animation: fadeUp 0.4s ease both;
          transition: transform 0.2s, border-color 0.2s;
        }
        .stat-card:hover { transform: translateY(-2px); border-color: #cbd5e1; }
        .stat-card__icon {
          width: 44px;
          height: 44px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .stat-card__body { display: flex; flex-direction: column; min-width: 0; }
        .stat-card__value {
          font-family: 'Syne', sans-serif;
          font-size: 22px;
          font-weight: 700;
          color: #0f172a;
          line-height: 1.1;
        }
        .stat-card__label { font-size: 12px; color: #64748b; margin-top: 3px; }
        .stat-card__glow {
          position: absolute;
          right: -20px;
          bottom: -20px;
          width: 80px;
          height: 80px;
          border-radius: 50%;
          opacity: 0.12;
          filter: blur(18px);
          pointer-events: none;
        }

        /* ── Content Grid ── */
        .content-grid {
          display: grid;
          grid-template-columns: 1fr 340px;
          gap: 20px;
          align-items: start;
        }
        .side-panels { display: flex; flex-direction: column; gap: 16px; }

        /* ── Panel ── */
        .panel {
          background: #ffffff;
          border: 1px solid #e2e8f0;
          border-radius: 18px;
          padding: 24px;
        }
        .panel__header {
          display: flex;
          align-items: center;
          justify-content: space-between;
          margin-bottom: 20px;
        }
        .panel__title {
          font-family: 'Syne', sans-serif;
          font-size: 16px;
          font-weight: 700;
          color: #0f172a;
          margin: 0;
        }
        .panel__action {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 12px;
          color: #6366f1;
          text-decoration: none;
          transition: gap 0.15s;
        }
        .panel__action:hover { gap: 6px; }

        /* ── Result List ── */
        .result-list { display: flex; flex-direction: column; gap: 4px; }
        .result-row {
          display: flex;
          align-items: center;
          justify-content: space-between;
          padding: 12px 14px;
          border-radius: 12px;
          text-decoration: none;
          background: transparent;
          border: 1px solid transparent;
          transition: all 0.18s;
          animation: fadeUp 0.35s ease both;
        }
        .result-row:hover { background: #f8fafc; border-color: #e2e8f0; }
        .result-row__left { display: flex; align-items: center; gap: 12px; }
        .result-row__icon {
          width: 34px;
          height: 34px;
          border-radius: 9px;
          background: rgba(99,102,241,0.12);
          display: flex;
          align-items: center;
          justify-content: center;
          color: #818cf8;
          flex-shrink: 0;
        }
        .result-row__title { font-size: 14px; font-weight: 500; color: #0f172a; margin: 0 0 3px; }
        .result-row__date {
          display: flex;
          align-items: center;
          gap: 4px;
          font-size: 11px;
          color: #64748b;
        }
        .result-row__right { display: flex; flex-direction: column; align-items: flex-end; gap: 3px; }
        .result-row__score { font-size: 15px; font-weight: 700; }
        .result-row__score--good { color: #22c55e; }
        .result-row__score--mid { color: #f59e0b; }
        .result-row__score--low { color: #ef4444; }
        .result-row__marks { font-size: 11px; color: #64748b; }

        /* ── Quick Actions ── */
        .quick-actions { display: flex; flex-direction: column; gap: 6px; }
        .quick-action {
          display: flex;
          align-items: center;
          gap: 14px;
          padding: 13px 14px;
          border-radius: 12px;
          text-decoration: none;
          border: 1px solid transparent;
          transition: all 0.18s;
        }
        .quick-action:hover { background: #f8fafc; border-color: #e2e8f0; }
        .quick-action__icon {
          width: 38px;
          height: 38px;
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;
        }
        .quick-action__icon--blue { background: rgba(99,102,241,0.15); color: #818cf8; }
        .quick-action__icon--green { background: rgba(34,197,94,0.12); color: #4ade80; }
        .quick-action__icon--amber { background: rgba(245,158,11,0.12); color: #fbbf24; }
        .quick-action__label { font-size: 14px; font-weight: 600; color: #0f172a; margin: 0 0 2px; }
        .quick-action__desc { font-size: 12px; color: #64748b; margin: 0; }
        .quick-action__arrow { color: #374151; margin-left: auto; transition: transform 0.15s; }
        .quick-action:hover .quick-action__arrow { transform: translateX(3px); color: #64748b; }

        /* ── Streak Panel ── */
        .streak-panel {
          background: linear-gradient(135deg, rgba(249,115,22,0.15), rgba(239,68,68,0.1));
          border-color: rgba(249,115,22,0.2) !important;
          display: flex;
          align-items: center;
          gap: 18px;
        }
        .streak-panel__icon {
          width: 52px;
          height: 52px;
          border-radius: 14px;
          background: rgba(249,115,22,0.2);
          display: flex;
          align-items: center;
          justify-content: center;
          color: #fb923c;
          flex-shrink: 0;
        }
        .streak-panel__number { font-family: 'Syne', sans-serif; font-size: 30px; font-weight: 800; color: #7c2d12; line-height: 1; margin: 0 0 4px; }
        .streak-panel__label { font-size: 13px; font-weight: 600; color: #7c2d12; margin: 0 0 3px; }
        .streak-panel__sub { font-size: 11px; color: #9a3412; margin: 0; }
        .performance-panel__copy {
          font-size: 12px;
          color: #64748b;
          margin: 0 0 10px;
        }
        .score-bar {
          width: 100%;
          height: 10px;
          background: #e2e8f0;
          border-radius: 999px;
          overflow: hidden;
          margin-bottom: 8px;
        }
        .score-bar__fill {
          height: 100%;
          border-radius: 999px;
          transition: width 0.35s ease;
        }
        .performance-panel__meta {
          display: flex;
          justify-content: space-between;
          font-size: 11px;
          color: #94a3b8;
        }

        /* ── Empty State ── */
        .empty-state { text-align: center; padding: 40px 20px; }
        .empty-state__icon { width: 56px; height: 56px; border-radius: 16px; background: #f1f5f9; display: flex; align-items: center; justify-content: center; margin: 0 auto 14px; color: #64748b; }
        .empty-state__title { font-size: 15px; font-weight: 600; color: #475569; margin: 0 0 6px; }
        .empty-state__desc { font-size: 13px; color: #64748b; margin: 0 0 16px; }

        /* ── Loading skeleton ── */
        .loading-list { display: flex; flex-direction: column; gap: 8px; }
        .loading-item {
          height: 58px;
          border-radius: 12px;
          background: linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%);
          background-size: 200%;
          animation: shimmer 1.4s infinite;
        }

        /* ── Animations ── */
        @keyframes fadeUp {
          from { opacity: 0; transform: translateY(10px); }
          to   { opacity: 1; transform: translateY(0); }
        }
        @keyframes shimmer {
          from { background-position: 200% 0; }
          to   { background-position: -200% 0; }
        }

        /* ── Responsive ── */
        @media (max-width: 1100px) {
          .stats-grid { grid-template-columns: repeat(2, 1fr); }
          .content-grid { grid-template-columns: 1fr; }
        }
        @media (max-width: 768px) {
          .sidebar { display: none; }
          .dashboard__main { padding: 20px 16px; }
          .mobile-nav { display: flex; }
          .stats-grid { grid-template-columns: repeat(2, 1fr); gap: 12px; }
          .dashboard__header { flex-direction: column; gap: 14px; }
          .focus-banner {
            flex-direction: column;
            align-items: flex-start;
            padding: 18px;
          }
          .focus-banner__right {
            align-items: flex-start;
          }
        }
      `}</style>
    </div>
  );
};

export default StudentDashboard;
