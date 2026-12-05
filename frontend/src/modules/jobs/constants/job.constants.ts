import type { JobStatus } from '../types/job.types';

export const JOB_STATUS_OPTIONS = [
  'To Apply',
  'Applied',
  'In Progress',
  'Rejected',
  'Not considering',
  'Not relevant',
  'Pending',
  'Duplicate',
  'Other',
] as const;

export const JOB_REFERRAL_STATUS_OPTIONS = [
  'Not asking',
  'Referral required',
  'Referral asked',
  'Referral got',
  'Other',
] as const;

export const NO_REFERRAL_MODE_STATUSES: JobStatus[] = ['Pending', 'To Apply'];

export const DEFAULT_JOB_STATUS = JOB_STATUS_OPTIONS[0];
export const DEFAULT_JOB_REFERRAL_STATUS = JOB_REFERRAL_STATUS_OPTIONS[0];

export const STATUS_DROPDOWN_OPTIONS = JOB_STATUS_OPTIONS.map((option) => ({
  value: option,
  label: option,
}));

export const REFERRAL_STATUS_DROPDOWN_OPTIONS = JOB_REFERRAL_STATUS_OPTIONS.map(
  (option) => ({
    value: option,
    label: option,
  }),
);

export const COOLING_PERIOD_MONTH_OPTIONS = [3, 6, 9, 12];
export const DEFAULT_COOLING_PERIOD_MONTHS = 6;
