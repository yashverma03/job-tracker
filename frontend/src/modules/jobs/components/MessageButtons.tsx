import toast from 'react-hot-toast';

import { useClipboard } from '../../../common/hooks/useClipboard';
import { useAppConfigQuery } from '../hooks/useAppConfigQuery';
import type { AppConfigResponse } from '../interfaces/config.interfaces';
import type { Job } from '../types/job.types';
import {
  getEmailMessage,
  getLongReferralMessage,
  getShortReferralMessage,
} from '../utils/messageGenerator';
import styles from './MessageButtons.module.css';

interface MessageButtonsProps {
  jobs: Job[];
}

export function MessageButtons({ jobs }: MessageButtonsProps) {
  const { copy } = useClipboard();
  const { data: config } = useAppConfigQuery();

  const copyMessage = (
    generateMessage: (jobs: Job[], config: AppConfigResponse) => string,
  ) => {
    if (!config) return;
    try {
      copy(generateMessage(jobs, config));
    } catch (error) {
      toast.error(
        error instanceof Error ? error.message : 'Failed to generate message',
      );
    }
  };

  return (
    <div className={styles.container}>
      <button
        type="button"
        className={styles.button}
        disabled={!config}
        onClick={() => copyMessage(getShortReferralMessage)}
      >
        Short
      </button>
      <button
        type="button"
        className={styles.button}
        disabled={!config}
        onClick={() => copyMessage(getLongReferralMessage)}
      >
        Long
      </button>
      <button
        type="button"
        className={styles.button}
        disabled={!config}
        onClick={() => copyMessage(getEmailMessage)}
      >
        Email
      </button>
    </div>
  );
}
