import { useState, useEffect } from 'react';
import { useSelector, useDispatch } from 'react-redux';
import { Bell, X, Trash2 } from 'lucide-react';
import { useGetNotificationsQuery, useMarkAsReadMutation, useDeleteNotificationMutation } from '../api/notificationApi';
import { selectIsAuthenticated, logout } from '../store/authSlice';

const NotificationBell = () => {
  const isAuthenticated = useSelector(selectIsAuthenticated);
  const dispatch = useDispatch();
  const [stopPolling, setStopPolling] = useState(false);

  const { data: notificationsData = [], isLoading, error } = useGetNotificationsQuery(undefined, { 
    skip: !isAuthenticated || stopPolling,
    pollingInterval: (isAuthenticated && !stopPolling) ? 1000 : 0
  });

  useEffect(() => {
    if (error) {
      setStopPolling(true);
      if (error?.status === 401) {
        dispatch(logout()); 
      }
    }
  }, [error, dispatch]);

  const [markAsRead] = useMarkAsReadMutation();
  const [deleteNotification] = useDeleteNotificationMutation();
  const [showDropdown, setShowDropdown] = useState(false);

  const unreadCount = notificationsData?.filter(n => !n.read).length || 0;

  const handleMarkAsRead = async (notificationId) => {
    try {
      await markAsRead(notificationId).unwrap();
    } catch (err) {
      console.error('Failed to mark notification as read:', err);
    }
  };

  const handleDelete = async (e, notificationId) => {
    e.stopPropagation();
    try {
      await deleteNotification(notificationId).unwrap();
    } catch (err) {
      console.error('Failed to delete notification:', err);
    }
  };

  const getNotificationIcon = (type) => {
    switch (type) {
      case 'quiz':
        return '📝';
      case 'dispute':
        return '⚖️';
      case 'system':
        return 'ℹ️';
      default:
        return '🔔';
    }
  };

  const getNotificationColor = (type) => {
    switch (type) {
      case 'quiz':
        return 'border-l-blue-500 bg-blue-50';
      case 'dispute':
        return 'border-l-amber-500 bg-amber-50';
      case 'system':
        return 'border-l-gray-500 bg-gray-50';
      default:
        return 'border-l-gray-400 bg-gray-50';
    }
  };

  const formatTime = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffInMs = now - date;
    const diffInMins = Math.floor(diffInMs / (1000 * 60));
    const diffInHours = Math.floor(diffInMs / (1000 * 60 * 60));
    const diffInDays = Math.floor(diffInMs / (1000 * 60 * 60 * 24));

    if (diffInMins < 1) return 'just now';
    if (diffInMins < 60) return `${diffInMins}m ago`;
    if (diffInHours < 24) return `${diffInHours}h ago`;
    if (diffInDays < 7) return `${diffInDays}d ago`;
    return date.toLocaleDateString();
  };

  return (
    <div className="relative">
      <button
        onClick={() => setShowDropdown(!showDropdown)}
        className="p-2 hover:bg-gray-200 rounded-full relative transition-colors"
        title="Notifications"
      >
        <Bell className="w-5 h-5 text-gray-700" />
        {unreadCount > 0 && (
          <span className="absolute top-0 right-0 bg-red-500 text-white text-xs rounded-full w-5 h-5 flex items-center justify-center">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
      </button>

      {/* Dropdown */}
      {showDropdown && (
        <div className="absolute right-0 mt-2 w-96 bg-white rounded-lg shadow-lg z-50 border border-gray-200 max-h-96 overflow-Y-auto">
          <div className="p-4 border-b border-gray-200 flex justify-between items-center">
            <h3 className="font-bold text-gray-900">Notifications</h3>
            <button
              onClick={() => setShowDropdown(false)}
              className="text-gray-500 hover:text-gray-700"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {isLoading && (
            <div className="p-4 text-center text-gray-500">Loading...</div>
          )}

          {error && (
            <div className="p-4 text-center text-red-500 text-sm">
              Failed to load notifications
            </div>
          )}

          {notificationsData && notificationsData.length === 0 && !isLoading && (
            <div className="p-4 text-center text-gray-500 text-sm">
              No notifications yet
            </div>
          )}

          <div className="divide-y">
            {notificationsData?.map((notif) => (
              <div
                key={notif._id || notif.id}
                className={`p-3 border-l-4 cursor-pointer transition-all ${getNotificationColor(
                  notif.type
                )} ${!notif.read ? 'bg-opacity-100' : 'bg-opacity-60'}`}
                onClick={() => {
                  if (!notif.read) {
                    handleMarkAsRead(notif._id || notif.id);
                  }
                }}
              >
                <div className="flex justify-between items-start gap-2">
                  <div className="flex-1">
                      <div className="flex items-center gap-2 justify-between w-full">
                        <div className="flex items-center gap-2">
                          <span className="text-lg">{getNotificationIcon(notif.type)}</span>
                          <h4 className={`text-sm font-semibold ${!notif.read ? 'text-gray-900' : 'text-gray-700'}`}>
                            {notif.title}
                          </h4>
                          {!notif.read && (
                            <span className="inline-block w-2 h-2 bg-blue-500 rounded-full"></span>
                          )}
                        </div>
                        <button
                          onClick={(e) => handleDelete(e, notif._id)}
                          className="p-1 rounded-full hover:bg-gray-200 text-gray-400 hover:text-red-500 transition-colors"
                          title="Delete notification"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                    </div>
                    <p className="text-sm text-gray-600 mt-1">{notif.message}</p>
                    <p className="text-xs text-gray-500 mt-1">{formatTime(notif.created_at)}</p>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default NotificationBell;
