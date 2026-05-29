// frontend/src/App.jsx
// Purpose: Main application layout — dark architectural theme

import { useState, useCallback, useEffect } from 'react';
import toast, { Toaster } from 'react-hot-toast';
import { Pencil, Trash2 } from 'lucide-react';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import ConstraintDisplay from './components/ConstraintDisplay';
import VastuPanel from './components/VastuPanel';
import CostBreakdown from './components/CostBreakdown';
import FloorPlanView from './components/FloorPlanView';
import ThreeDViewer from './components/ThreeDViewer';
import ExportPanel from './components/ExportPanel';
import CompareVariants from './components/CompareVariants';
import MetricsDashboard from './components/MetricsDashboard';
import { useFloorPlanAPI } from './hooks/useFloorPlanAPI';
import './App.css';

let msgId = 0;
const nextId = () => ++msgId;

export default function App() {
  const [activeTab, setActiveTab] = useState('generate');
  const [messages, setMessages] = useState([]);
  const [inputValue, setInputValue] = useState('');
  const [thinking, setThinking] = useState(false);
  const [constraints, setConstraints] = useState(null);
  const [vastu, setVastu] = useState(null);
  const [cost, setCost] = useState(null);
  const [svg, setSvg] = useState(null);
  const [roomData, setRoomData] = useState([]);
  const [gltfUrl, setGltfUrl] = useState(null);
  const [history, setHistory] = useState([]);
  const [tier, setTier] = useState('standard');
  const [backendStatus, setBackendStatus] = useState('checking');
  const [stats, setStats] = useState({ generations: 0, avgVastu: 0 });

  const api = useFloorPlanAPI();

  useEffect(() => {
    api.healthCheck().then((h) => setBackendStatus(h.status === 'ok' ? 'online' : 'offline'));
    api.getHistory().then(setHistory).catch(() => {});
  }, []);

  const addMessage = (role, content) => {
    setMessages((m) => [...m, { id: nextId(), role, content, timestamp: Date.now() }]);
  };

  const processInput = useCallback(async (text, isRefine = false) => {
    if (!text.trim()) return;
    addMessage('user', text);
    setInputValue('');
    setThinking(true);

    try {
      let c;
      if (isRefine && constraints) {
        const refined = await api.refine(constraints, text);
        c = refined.constraints;
        addMessage('ai', `**Updated design:**\n${refined.change_summary.map((s) => `- ${s}`).join('\n') || '- Constraints refined'}`);
      } else {
        c = await api.extractConstraints(text);
        if (c.validation_errors?.length) {
          addMessage('ai', `**Validation Error:**\n${c.validation_errors.map((e) => `- ${e}`).join('\n')}`);
          setConstraints(c);
          setThinking(false);
          return;
        }
        addMessage('ai', `**Extracted ${c.bhk_label}** — ${c.total_area_sqft || 'auto'} sqft, ${c.orientation || 'any'} facing.\nGenerating floor plan…`);
      }

      setConstraints(c);

      const [fp, v, co] = await Promise.all([
        api.generateFloorplan(c),
        api.vastuCheck(c),
        api.estimateCost(c, tier),
      ]);

      setSvg(fp.svg);
      setRoomData(fp.room_data || []);
      setVastu(v);
      setCost(co);

      const gen3d = await api.generate3D(fp.svg, c).catch(() => null);
      if (gen3d?.gltf_url) setGltfUrl(gen3d.gltf_url);

      setStats((s) => ({
        generations: s.generations + 1,
        avgVastu: Math.round(((s.avgVastu * s.generations) + v.overall_score) / (s.generations + 1)),
      }));

      addMessage('ai', `**Done!** Vastu: **${v.overall_score}/100** (${v.grade})\nCost: **${co.grand_total_formatted}**\nGeneration: ${fp.generation_time_ms?.toFixed(0)}ms`);
      toast.success('Floor plan generated!');
      api.getHistory().then(setHistory).catch(() => {});
    } catch (err) {
      addMessage('ai', `**Error:** ${err.message}\n\nMake sure the backend is running:\n\`cd backend && uvicorn main:app --reload --port 8000\``);
      toast.error(err.message.slice(0, 80));
    } finally {
      setThinking(false);
    }
  }, [constraints, tier, api]);

  const handleSend = (text) => {
    const isRefine = constraints && messages.length > 2;
    processInput(text, isRefine);
  };

  const handleTierChange = async (newTier) => {
    setTier(newTier);
    if (constraints) {
      const co = await api.estimateCost(constraints, newTier);
      setCost(co);
    }
  };

  const handleRename = useCallback(async (h) => {
    const current = h.name || h.constraints_json?.bhk_label || '';
    const name = window.prompt('Name this project:', current);
    if (name == null) return;
    const trimmed = name.trim();
    if (!trimmed) return;
    try {
      await api.renameHistory(h.id, trimmed);
      const list = await api.getHistory();
      setHistory(list);
      toast.success('Project renamed');
    } catch (err) {
      toast.error(err.message.slice(0, 80));
    }
  }, [api]);

  const handleDeleteHistory = useCallback(async (id) => {
    try {
      await api.deleteHistory(id);
      setHistory((prev) => prev.filter((x) => x.id !== id));
    } catch (err) {
      toast.error(err.message.slice(0, 80));
    }
  }, [api]);

  const handleRegenerate = useCallback(async () => {
    if (!constraints || thinking) return;
    setThinking(true);
    try {
      const variation = Math.floor(Math.random() * 900) + 1;
      const fp = await api.generateFloorplan(constraints, variation);
      setSvg(fp.svg);
      setRoomData(fp.room_data || []);
      toast.success('New layout variant generated!');
    } catch (err) {
      toast.error(err.message.slice(0, 80));
    } finally {
      setThinking(false);
    }
  }, [constraints, thinking, api]);

  return (
    <div className="app">
      <Toaster position="top-right" toastOptions={{ style: { background: '#161616', color: '#f0ede8' } }} />

      <header className="topbar">
        <div className="topbar-left">
          <span className="logo-text">ArchVastu AI</span>
        </div>
        <div className="topbar-center">
          <span className={`status-badge ${backendStatus}`}>
            {backendStatus === 'online' ? '● Online' : backendStatus === 'offline' ? '● Demo Mode' : '● Checking…'}
          </span>
        </div>
        <div className="topbar-right">
          <button type="button" className="mode-toggle" onClick={() => setActiveTab('about')}>
            Research
          </button>
        </div>
      </header>

      <div className="layout">
        <Sidebar
          activeTab={activeTab}
          onTabChange={setActiveTab}
          onQuickPrompt={(p) => { setInputValue(p); processInput(p); }}
          history={history}
          stats={stats}
        />

        <main className="main-content">
          {activeTab === 'generate' && (
            <>
              <div className="input-card panel">
                <h3>Describe Your Dream Home</h3>
                <ChatInterface
                  messages={messages}
                  onSend={handleSend}
                  onSuggestion={(s) => handleSend(s)}
                  thinking={thinking}
                  inputValue={inputValue}
                  onInputChange={setInputValue}
                />
              </div>

              <div className="results-grid">
                <ConstraintDisplay constraints={constraints} loading={thinking} />
                <VastuPanel report={vastu} loading={thinking} />
                <FloorPlanView svg={svg} roomData={roomData} onRegenerate={handleRegenerate} regenerating={thinking} loading={thinking} />
                <div className="room-list-panel panel">
                  <h3>Room Summary</h3>
                  {roomData.length === 0 ? (
                    <p className="empty-text">Rooms listed after generation</p>
                  ) : (
                    roomData.map((r) => (
                      <div key={r.id} className="room-row">
                        <span>{r.name}</span>
                        <span>{r.area_sqft} sqft</span>
                      </div>
                    ))
                  )}
                </div>
                <ThreeDViewer gltfUrl={gltfUrl} svg={svg} loading={thinking} roomData={roomData} constraints={constraints} />
                <CostBreakdown cost={cost} selectedTier={tier} onTierChange={handleTierChange} />
              </div>
            </>
          )}

          {activeTab === 'variants' && (
            <CompareVariants constraints={constraints} />
          )}

          {activeTab === 'history' && (
            <div className="panel history-panel">
              <h2>Saved Projects</h2>
              {history.length === 0 ? (
                <p>No history yet. Generate your first design!</p>
              ) : (
                history.map((h) => (
                  <div key={h.id} className="history-item">
                    <div>
                      <strong>{h.name || h.constraints_json?.bhk_label || h.input_text}</strong>
                      <small>{h.name ? `${h.constraints_json?.bhk_label || ''} · ` : ''}{new Date(h.created_at).toLocaleString()}</small>
                    </div>
                    <div className="history-meta">
                      {h.vastu_score && <span>Vastu: {h.vastu_score}</span>}
                      {h.cost_total && <span>₹{(h.cost_total / 100000).toFixed(1)}L</span>}
                      <button type="button" className="history-action" title="Rename project"
                        onClick={() => handleRename(h)}>
                        <Pencil size={14} />
                      </button>
                      <button type="button" className="history-action danger" title="Delete project"
                        onClick={() => handleDeleteHistory(h.id)}>
                        <Trash2 size={14} />
                      </button>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === 'export' && (
            <ExportPanel svg={svg} gltfUrl={gltfUrl} roomData={roomData} constraints={constraints} vastu={vastu} cost={cost} />
          )}

          {activeTab === 'about' && <MetricsDashboard />}
        </main>
      </div>
    </div>
  );
}
