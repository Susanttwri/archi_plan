// frontend/src/components/Skeleton.jsx
// Purpose: Lightweight shimmer placeholders shown while a panel is loading.

import PropTypes from 'prop-types';

export function SkeletonLine({ width = '100%', height = 14 }) {
  return <span className="skeleton-line" style={{ width, height }} />;
}

SkeletonLine.propTypes = {
  width: PropTypes.string,
  height: PropTypes.number,
};

export function SkeletonRows({ rows = 4 }) {
  return (
    <div className="skeleton-stack">
      {Array.from({ length: rows }).map((_, i) => (
        <SkeletonLine key={i} width={`${90 - i * 8}%`} />
      ))}
    </div>
  );
}

SkeletonRows.propTypes = {
  rows: PropTypes.number,
};

export function SkeletonBlock({ height = 200 }) {
  return <div className="skeleton-block" style={{ height }} />;
}

SkeletonBlock.propTypes = {
  height: PropTypes.number,
};
