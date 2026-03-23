import { useEffect, useCallback, useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { recordTabSwitch, selectTabSwitches, selectCurrentAttempt } from '../store/attemptSlice';
import { useReportTabSwitchMutation } from '../api/attemptApi';

export const useTabDetect = (warningThreshold = 3) => {
  const dispatch = useDispatch();
  const [reportTabSwitch] = useReportTabSwitchMutation();
  const tabSwitches = useSelector(selectTabSwitches);
  const currentAttempt = useSelector(selectCurrentAttempt);
  const [showWarning, setShowWarning] = useState(false);

  const handleVisibilityChange = useCallback(() => {
    if (document.hidden && currentAttempt?.attempt_id) {
      dispatch(recordTabSwitch());
      reportTabSwitch(currentAttempt.attempt_id).catch(console.error);
      setShowWarning(true);
    }
  }, [dispatch, currentAttempt, reportTabSwitch]);

  useEffect(() => {
    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => {
      document.removeEventListener('visibilitychange', handleVisibilityChange);
    };
  }, [handleVisibilityChange]);

  const dismissWarning = useCallback(() => {
    setShowWarning(false);
  }, []);

  return {
    tabSwitches,
    showWarning,
    dismissWarning,
    isOverThreshold: tabSwitches >= warningThreshold,
  };
};

export default useTabDetect;
