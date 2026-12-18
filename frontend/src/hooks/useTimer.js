import { useEffect, useCallback, useRef } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { decrementTime, selectTimeRemaining } from '../store/attemptSlice';

export const useTimer = (onTimeUp, isActive = true) => {
  const dispatch = useDispatch();
  const timeRemaining = useSelector(selectTimeRemaining);
  const intervalRef = useRef(null);

  const clearTimer = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
  }, []);

  const running = isActive && timeRemaining > 0;

  useEffect(() => {
    if (running) {
      intervalRef.current = setInterval(() => {
        dispatch(decrementTime());
      }, 1000);
    }

    return clearTimer;
  }, [running, dispatch, clearTimer]);

  useEffect(() => {
    if (timeRemaining === 0 && isActive && onTimeUp) {
      onTimeUp();
    }
  }, [timeRemaining, isActive, onTimeUp]);

  const formatTime = (seconds) => {
    const mins = Math.floor(seconds / 60);
    const secs = seconds % 60;
    return `${mins.toString().padStart(2, '0')}:${secs.toString().padStart(2, '0')}`;
  };

  return {
    timeRemaining,
    formattedTime: formatTime(timeRemaining),
    isExpired: timeRemaining === 0,
  };
};

export default useTimer;
