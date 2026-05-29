// frontend/src/components/VastuPanel.jsx
// Purpose: Vastu score ring + tips display

import PropTypes from 'prop-types';
import { SkeletonRows } from './Skeleton';

function ScoreRing({ score }) {
  const pct = score ?? 0;
  const color = pct >= 85 ? '#4ade80' : pct >= 70 ? '#c8a96e' : pct >= 55 ? '#fbbf24' : '#f87171';
  const circumference = 2 * Math.PI * 45;
  const offset = circumference - (pct / 100) * circumference;

  return (
    <div className="score-ring">
      <svg width="120" height="120" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r="45" fill="none" stroke="#2a2a2a" strokeWidth="10" />
        <circle
          cx="60" cy="60" r="45" fill="none" stroke={color} strokeWidth="10"
          strokeDasharray={circumference} strokeDashoffset={offset}
          strokeLinecap="round" transform="rotate(-90 60 60)"
        />
        <text x="60" y="58" textAnchor="middle" fill="#f0ede8" fontSize="24" fontWeight="bold">{pct}</text>
        <text x="60" y="75" textAnchor="middle" fill="#a09a92" fontSize="10">/ 100</text>
      </svg>
    </div>
  );
}

ScoreRing.propTypes = { score: PropTypes.number };

export default function VastuPanel({ report, loading }) {
  if (!report) {
    if (loading) {
      return (
        <div className="panel vastu-panel">
          <h3>Vastu Analysis</h3>
          <div className="skeleton-block" style={{ height: 120, width: 120, borderRadius: '50%', margin: '0 auto 1rem' }} />
          <SkeletonRows rows={4} />
        </div>
      );
    }
    return <div className="panel empty">Vastu analysis will appear after generation.</div>;
  }

  return (
    <div className="panel vastu-panel">
      <h3>Vastu Shastra Score</h3>
      <div className="vastu-header">
        <ScoreRing score={report.overall_score} />
        <div>
          <p className="grade">{report.grade}</p>
          <p className="rules-count">{report.compliant_rules?.length || 0} rules compliant</p>
        </div>
      </div>

      {report.compliant_rules?.length > 0 && (
        <div className="vastu-section good">
          <h4>✓ Compliant</h4>
          <ul>{report.compliant_rules.slice(0, 4).map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}

      {report.violations?.length > 0 && (
        <div className="vastu-section bad">
          <h4>✗ Violations</h4>
          <ul>{report.violations.slice(0, 3).map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}

      {report.recommendations?.length > 0 && (
        <div className="vastu-section tips">
          <h4>Recommendations</h4>
          <ul>{report.recommendations.slice(0, 3).map((r) => <li key={r}>{r}</li>)}</ul>
        </div>
      )}
    </div>
  );
}

VastuPanel.propTypes = { report: PropTypes.object, loading: PropTypes.bool };
