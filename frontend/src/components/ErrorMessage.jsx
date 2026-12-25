import React from 'react';
import { AlertTriangle, RefreshCw } from 'lucide-react';

export default function ErrorMessage({ title = 'An Error Occurred', message, onRetry }) {
  return (
    <div className="card" style={{ borderColor: 'var(--danger-glow)', background: 'rgba(239, 68, 68, 0.05)' }}>
      <div className="card-header">
        <div className="card-title" style={{ color: 'var(--danger)' }}>
          <AlertTriangle size={20} /> {title}
        </div>
      </div>
      <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem', marginBottom: '1rem' }}>
        {message}
      </p>
      {onRetry && (
        <button className="btn btn-outline" onClick={onRetry}>
          <RefreshCw size={14} /> Retry Request
        </button>
      )}
    </div>
  );
}
