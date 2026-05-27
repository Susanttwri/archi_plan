// frontend/src/App.jsx
// Purpose: Main application layout — dark architectural theme

import { useState, useCallback, useEffect } from 'react';
import toast, { Toaster } from 'react-hot-toast';
import Sidebar from './components/Sidebar';
import ChatInterface from './components/ChatInterface';
import ConstraintDisplay from './components/ConstraintDisplay';
import VastuPanel from './components/VastuPanel';
import CostBreakdown from './components/CostBreakdown';
import FloorPlanView from './components/FloorPlanView';
import ThreeDViewer from './components/ThreeDViewer';
import ExportPanel from './components/ExportPanel';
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
                <ConstraintDisplay constraints={constraints} />
                <VastuPanel report={vastu} />
                <FloorPlanView svg={svg} roomData={roomData} />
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
            <div className="panel">
              <h2>Compare Variants</h2>
              <p>Generate multiple design variants by refining your prompt:</p>
              <div className="variant-chips">
                {['Make kitchen open plan', 'Add balcony', 'Change to east facing', 'Premium finish cost'].map((v) => (
                  <button key={v} type="button" className="suggestion-chip" onClick={() => handleSend(v)}>{v}</button>
                ))}
              </div>
              {svg && <FloorPlanView svg={svg} roomData={roomData} />}
            </div>
          )}

          {activeTab === 'history' && (
            <div className="panel history-panel">
              <h2>Generation History</h2>
              {history.length === 0 ? (
                <p>No history yet. Generate your first design!</p>
              ) : (
                history.map((h) => (
                  <div key={h.id} className="history-item">
                    <div>
                      <strong>{h.constraints_json?.bhk_label || h.input_text}</strong>
                      <small>{h.created_at}</small>
                    </div>
                    <div className="history-meta">
                      {h.vastu_score && <span>Vastu: {h.vastu_score}</span>}
                      {h.cost_total && <span>₹{(h.cost_total / 100000).toFixed(1)}L</span>}
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {activeTab === 'export' && (
            <ExportPanel svg={svg} gltfUrl={gltfUrl} constraints={constraints} vastu={vastu} cost={cost} />
          )}

          {activeTab === 'about' && <MetricsDashboard />}
        </main>
      </div>
    </div>
  );
}
