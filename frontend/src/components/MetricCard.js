import React from 'react';

const MetricCard = ({ icon: Icon, label, value, trend, color = '#8b5cf6' }) => {
  return (
    <div className="metric-card" style={{ borderColor: color }}>
      <div className="metric-icon" style={{ color }}>
        <Icon size={28} />
      </div>
      <div className="metric-content">
        <p className="metric-label">{label}</p>
        <p className="metric-value" style={{ color }}>{value}</p>
        {trend && (
          <p className="metric-trend" style={{ color: trend > 0 ? '#10b981' : '#ef4444' }}>
            {trend > 0 ? '↑' : '↓'} {Math.abs(trend)}%
          </p>
        )}
      </div>
    </div>
  );
};

export default MetricCard;
