import React from 'react';
import { CheckCircle, AlertTriangle, XCircle, Info, HelpCircle } from 'lucide-react';

export default function StatusBadge({ status, variant }) {
  let badgeClass = 'badge-primary';
  let Icon = Info;

  const s = String(status || '').toUpperCase();

  if (
    variant === 'success' ||
    s === 'PASS' ||
    s === 'ONLINE' ||
    s.includes('IMPROVEMENT') ||
    s.includes('MATCH') ||
    (s.includes('VERIFIED') && !s.includes('NO-GAIN'))
  ) {
    badgeClass = 'badge-success';
    Icon = CheckCircle;
  } else if (variant === 'danger' || s === 'FAIL' || s.includes('FAILED') || s.includes('OFFLINE') || s.includes('ERROR')) {
    badgeClass = 'badge-danger';
    Icon = XCircle;
  } else if (
    variant === 'warning' ||
    s === 'INCONCLUSIVE' ||
    s.includes('FALSIFIED') ||
    s.includes('HARDWARE') ||
    s.includes('GAP') ||
    s.includes('NO-GAIN') ||
    s.includes('RECONCILED') ||
    s.includes('NOT MEASURED')
  ) {
    badgeClass = 'badge-warning';
    Icon = s === 'INCONCLUSIVE' || s.includes('GAP') ? HelpCircle : AlertTriangle;
  }

  return (
    <span className={`badge ${badgeClass}`}>
      <Icon size={12} /> {status}
    </span>
  );
}
