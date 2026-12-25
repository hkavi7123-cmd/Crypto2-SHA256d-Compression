import React from 'react';

export default function MetricCard({ title, value, subtitle, icon: Icon, color = 'var(--primary)' }) {
  return (
    <div className="metric-card">
      <div className="metric-card-top">
        <span>{title}</span>
        {Icon && (
          <div className="metric-icon-box" style={{ color: color }}>
            <Icon size={18} />
          </div>
        )}
      </div>
      <div className="metric-value-text" style={{ color: color }}>
        {value}
      </div>
      {subtitle && <div className="metric-subtitle-text">{subtitle}</div>}
    </div>
  );
}
