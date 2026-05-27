// frontend/src/components/CostBreakdown.jsx
// Purpose: Cost estimate with charts

import PropTypes from 'prop-types';
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell } from 'recharts';
import { formatINR } from '../utils/helpers';

const COLORS = ['#c8a96e', '#4ade80', '#60a5fa', '#f472b6'];

export default function CostBreakdown({ cost, onTierChange, selectedTier }) {
  if (!cost) {
    return <div className="panel empty">Cost estimate will appear after generation.</div>;
  }

  const chartData = [
    { name: 'Structure', value: cost.structure_subtotal },
    { name: 'Finishing', value: cost.finishing_subtotal },
    { name: 'Fixtures', value: cost.fixtures_subtotal },
  ].filter((d) => d.value > 0);

  const tiers = ['basic', 'standard', 'premium', 'luxury'];

  return (
    <div className="panel cost-breakdown">
      <h3>Construction Cost Estimate</h3>
      <div className="cost-total">
        <span className="amount">{cost.grand_total_formatted}</span>
        <span className="per-sqft">₹{cost.cost_per_sqft?.toLocaleString('en-IN')}/sqft effective</span>
      </div>
      <p className="emi">{cost.emi_formatted}</p>

      <div className="tier-selector">
        {tiers.map((t) => (
          <button
            key={t}
            type="button"
            className={`tier-btn ${selectedTier === t ? 'active' : ''}`}
            onClick={() => onTierChange?.(t)}
          >
            {t}
            {cost.tier_comparison?.[t] && (
              <small>{formatINR(cost.tier_comparison[t])}</small>
            )}
          </button>
        ))}
      </div>

      {chartData.length > 0 && (
        <ResponsiveContainer width="100%" height={180}>
          <BarChart data={chartData}>
            <XAxis dataKey="name" stroke="#a09a92" fontSize={11} />
            <YAxis stroke="#a09a92" fontSize={11} tickFormatter={(v) => `${(v / 100000).toFixed(0)}L`} />
            <Tooltip formatter={(v) => formatINR(v)} contentStyle={{ background: '#161616', border: '1px solid #2a2a2a' }} />
            <Bar dataKey="value" radius={[4, 4, 0, 0]}>
              {chartData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      )}

      <div className="line-items">
        {cost.line_items?.slice(0, 6).map((item) => (
          <div key={item.name} className="line-item">
            <span>{item.name}</span>
            <span>{formatINR(item.amount_inr)}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

CostBreakdown.propTypes = {
  cost: PropTypes.object,
  onTierChange: PropTypes.func,
  selectedTier: PropTypes.string,
};
