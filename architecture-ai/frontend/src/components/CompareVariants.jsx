// frontend/src/components/CompareVariants.jsx
// Purpose: Compare 1 BHK / 2 BHK / 3 BHK layouts of the same brief side-by-side.

import { useState, useCallback, useEffect } from 'react';
import PropTypes from 'prop-types';
import { RefreshCw, LayoutGrid } from 'lucide-react';
import { useFloorPlanAPI } from '../hooks/useFloorPlanAPI';

const CONFIGS = [
  { beds: 1, baths: 1, label: '1 BHK' },
  { beds: 2, baths: 2, label: '2 BHK' },
  { beds: 3, baths: 3, label: '3 BHK' },
];

function withBhk(base, cfg) {
  return {
    ...base,
    bedrooms: cfg.beds,
    bathrooms: cfg.baths,
    bhk_label: `${cfg.beds}BHK`,
  };
}

export default function CompareVariants({ constraints }) {
  const api = useFloorPlanAPI();
  const [variants, setVariants] = useState([]);
  const [loading, setLoading] = useState(false);

  const generate = useCallback(async () => {
    if (!constraints) return;
    setLoading(true);
    try {
      const results = await Promise.all(
        CONFIGS.map((cfg) => api.generateFloorplan(withBhk(constraints, cfg)))
      );
      setVariants(
        results.map((r, i) => ({
          label: CONFIGS[i].label,
          beds: CONFIGS[i].beds,
          svg: r.svg,
          rooms: r.room_data || [],
        }))
      );
    } catch {
      // keep previous variants on failure
    } finally {
      setLoading(false);
    }
  }, [constraints, api]);

  // Auto-generate the comparison when the brief is available.
  useEffect(() => {
    if (constraints) generate();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [constraints?.orientation, constraints?.total_area_sqft, constraints?.style]);

  if (!constraints) {
    return (
      <div className="panel">
        <h2>Compare 1 / 2 / 3 BHK</h2>
        <p className="empty-text">Generate a design first, then compare BHK options here.</p>
      </div>
    );
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2><LayoutGrid size={18} style={{ verticalAlign: '-3px', marginRight: 6 }} />Compare 1 / 2 / 3 BHK</h2>
        <button type="button" className="primary-btn" onClick={generate} disabled={loading}>
          <RefreshCw size={16} className={loading ? 'spin' : ''} />
          {loading ? ' Generating…' : ' Refresh'}
        </button>
      </div>
      <p className="empty-text">
        Same plot{constraints.orientation ? `, ${constraints.orientation}-facing` : ''}
        {constraints.total_area_sqft ? `, ${constraints.total_area_sqft} sqft` : ''} — compared as 1, 2 and 3 bedroom layouts.
      </p>

      {variants.length === 0 ? (
        <div className="variants-empty">
          <LayoutGrid size={36} />
          <p>{loading ? 'Generating layouts…' : 'Click “Refresh” to build the 1/2/3 BHK comparison.'}</p>
        </div>
      ) : (
        <div className="variants-grid">
          {variants.map((v) => (
            <div key={v.label} className="variant-card">
              <div className="variant-head">
                <strong>{v.label}</strong>
                <span>{v.rooms.length} rooms</span>
              </div>
              <div className="variant-svg" dangerouslySetInnerHTML={{ __html: v.svg }} />
              <div className="variant-meta">
                {v.beds} bedroom{v.beds > 1 ? 's' : ''} · {Math.round(v.rooms.reduce((s, r) => s + (r.area_sqft || 0), 0))} sqft
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

CompareVariants.propTypes = {
  constraints: PropTypes.object,
};
