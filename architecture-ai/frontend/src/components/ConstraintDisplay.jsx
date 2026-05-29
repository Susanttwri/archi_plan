// frontend/src/components/ConstraintDisplay.jsx
// Purpose: Extracted JSON constraints display

import PropTypes from 'prop-types';
import { SkeletonRows } from './Skeleton';

export default function ConstraintDisplay({ constraints, loading }) {
  if (!constraints) {
    if (loading) {
      return (
        <div className="panel constraint-display">
          <h3>Extracted Constraints</h3>
          <SkeletonRows rows={6} />
        </div>
      );
    }
    return <div className="panel empty">No constraints extracted yet.</div>;
  }

  const fields = [
    ['BHK', constraints.bhk_label],
    ['Bedrooms', constraints.bedrooms],
    ['Bathrooms', constraints.bathrooms],
    ['Area', constraints.total_area_sqft ? `${constraints.total_area_sqft} sqft` : 'Auto'],
    ['Orientation', constraints.orientation || '—'],
    ['Kitchen', constraints.kitchen_type],
    ['Style', constraints.style],
    ['Confidence', `${(constraints.confidence_score * 100).toFixed(0)}%`],
  ];

  const rooms = [
    constraints.living_room && 'Living',
    constraints.pooja_room && 'Pooja',
    constraints.balcony && 'Balcony',
    constraints.study_room && 'Study',
    constraints.servant_quarters && 'Servant Qtrs',
    constraints.garden && 'Garden',
    constraints.garage && 'Garage',
  ].filter(Boolean);

  return (
    <div className="panel constraint-display">
      <h3>Extracted Constraints</h3>
      <div className="constraint-grid">
        {fields.map(([k, v]) => (
          <div key={k} className="constraint-item">
            <span className="label">{k}</span>
            <span className="value">{v}</span>
          </div>
        ))}
      </div>
      {rooms.length > 0 && (
        <div className="room-tags">
          {rooms.map((r) => (
            <span key={r} className="tag">{r}</span>
          ))}
        </div>
      )}
      {constraints.validation_errors?.length > 0 && (
        <div className="validation-errors">
          {constraints.validation_errors.map((e) => (
            <p key={e}>⚠ {e}</p>
          ))}
        </div>
      )}
      {constraints.adjacency_rules?.length > 0 && (
        <div className="adjacency">
          <small>Adjacency: {constraints.adjacency_rules.join(', ')}</small>
        </div>
      )}
    </div>
  );
}

ConstraintDisplay.propTypes = {
  constraints: PropTypes.object,
  loading: PropTypes.bool,
};
