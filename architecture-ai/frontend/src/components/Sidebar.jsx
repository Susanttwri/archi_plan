// frontend/src/components/Sidebar.jsx
// Purpose: Navigation, history, quick prompts

import PropTypes from 'prop-types';
import { History, Sparkles, BarChart3, Home } from 'lucide-react';

const QUICK_PROMPTS = [
  '3BHK house 1200 sqft south-facing with 2 bathrooms, pooja room, balcony',
  '2BHK flat 800 sqft north-facing open kitchen',
  '4BHK villa 2400 sqft east facing modular kitchen',
  '1BHK compact 500 sqft west facing',
];

export default function Sidebar({ activeTab, onTabChange, onQuickPrompt, history, stats }) {
  const tabs = [
    { id: 'generate', label: 'Generate', icon: Home },
    { id: 'variants', label: 'Compare Variants', icon: Sparkles },
    { id: 'history', label: 'History', icon: History },
    { id: 'export', label: 'Export', icon: BarChart3 },
    { id: 'about', label: 'About', icon: BarChart3 },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <img src="/src/assets/logo.svg" alt="ArchVastu" className="logo-icon" onError={(e) => { e.target.style.display = 'none'; }} />
        <h2>ArchVastu AI</h2>
        <p className="subtitle">Text & Voice to 3D Architecture</p>
      </div>

      <nav className="sidebar-nav">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            className={`nav-item ${activeTab === id ? 'active' : ''}`}
            onClick={() => onTabChange(id)}
          >
            <Icon size={18} />
            {label}
          </button>
        ))}
      </nav>

      <div className="sidebar-section">
        <h3>Quick Prompts</h3>
        {QUICK_PROMPTS.map((p) => (
          <button key={p} type="button" className="prompt-chip" onClick={() => onQuickPrompt(p)}>
            {p.slice(0, 45)}…
          </button>
        ))}
      </div>

      {stats && (
        <div className="sidebar-section stats">
          <h3>Session Stats</h3>
          <div className="stat-row"><span>Generations</span><strong>{stats.generations}</strong></div>
          <div className="stat-row"><span>Avg Vastu</span><strong>{stats.avgVastu || '—'}</strong></div>
        </div>
      )}

      {history?.length > 0 && (
        <div className="sidebar-section">
          <h3>Recent</h3>
          {history.slice(0, 3).map((h) => (
            <div key={h.id} className="history-mini">
              <span>{h.input_text?.slice(0, 30)}</span>
              {h.vastu_score && <small>{h.vastu_score}/100</small>}
            </div>
          ))}
        </div>
      )}
    </aside>
  );
}

Sidebar.propTypes = {
  activeTab: PropTypes.string.isRequired,
  onTabChange: PropTypes.func.isRequired,
  onQuickPrompt: PropTypes.func.isRequired,
  history: PropTypes.array,
  stats: PropTypes.object,
};
