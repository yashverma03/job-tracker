import { useState } from 'react';

import dayjs from 'dayjs';
import { X } from 'lucide-react';

import { Dropdown } from '../../../common/components/Dropdown';
import { COOLING_PERIOD_MONTH_OPTIONS } from '../constants/job.constants';
import styles from './CoolingPeriodModal.module.css';

const DATE_FORMAT = 'DD MMM YYYY';

const MONTH_DROPDOWN_OPTIONS = COOLING_PERIOD_MONTH_OPTIONS.map((months) => ({
  value: String(months),
  label: `${months} months`,
}));

interface CoolingPeriodModalProps {
  initialMonths: number;
  onClose: () => void;
  onApply: (months: number) => void;
}

export function CoolingPeriodModal({
  initialMonths,
  onClose,
  onApply,
}: CoolingPeriodModalProps) {
  const [months, setMonths] = useState(initialMonths);
  const isDirty = months !== initialMonths;

  return (
    <div
      className={styles.overlay}
      onMouseDown={(event) => {
        if (event.target === event.currentTarget && !isDirty) onClose();
      }}
    >
      <div className={styles.modal}>
        <div className={styles.headerRow}>
          <h2 className={styles.heading}>Set cooling period</h2>
          <button
            type="button"
            className={styles.closeButton}
            onClick={onClose}
            aria-label="Close"
          >
            <X size={18} />
          </button>
        </div>

        <Dropdown
          label="Cooling period"
          value={String(months)}
          onChange={(value) => setMonths(Number(value))}
          options={MONTH_DROPDOWN_OPTIONS}
        />

        <p className={styles.hint}>
          Ends on {dayjs().add(months, 'month').format(DATE_FORMAT)}
        </p>

        <div className={styles.actions}>
          <button type="button" className={styles.cancelButton} onClick={onClose}>
            Cancel
          </button>
          <button
            type="button"
            className={styles.submitButton}
            onClick={() => onApply(months)}
          >
            Apply
          </button>
        </div>
      </div>
    </div>
  );
}
