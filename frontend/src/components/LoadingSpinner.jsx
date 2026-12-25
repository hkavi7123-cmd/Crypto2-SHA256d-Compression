import React from 'react';
import { Activity } from 'lucide-react';

export default function LoadingSpinner({ text = 'Loading Crypto2 Platform Data...' }) {
  return (
    <div style={{
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '4rem 2rem',
      color: 'var(--accent)',
      gap: '1rem'
    }}>
      <Activity className="animate-spin" size={42} />
      <span style={{ fontSize: '1rem', fontWeight: 600, color: 'var(--text-muted)' }}>{text}</span>
    </div>
  );
}
