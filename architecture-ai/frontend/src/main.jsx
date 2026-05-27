// frontend/src/main.jsx
import React from 'react';
import ReactDOM from 'react-dom/client';
import { QueryClient, QueryClientProvider } from 'react-query';
import App from './App';

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, refetchOnWindowFocus: false } },
});

class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { error: null };
  }
  static getDerivedStateFromError(error) { return { error }; }
  render() {
    if (this.state.error) {
      return (
        <div style={{
          display:'flex', flexDirection:'column', alignItems:'center',
          justifyContent:'center', minHeight:'100vh',
          background:'#0f0f0f', color:'#f0ede8', fontFamily:'sans-serif',
          gap:16, padding:24,
        }}>
          <h2 style={{ color:'#c8a96e' }}>ArchVastu AI — Startup Error</h2>
          <pre style={{
            background:'#1a1a1a', border:'1px solid #333', borderRadius:8,
            padding:16, maxWidth:700, overflowX:'auto', fontSize:13, color:'#f87171',
          }}>
            {this.state.error?.message || String(this.state.error)}
          </pre>
          <button
            style={{ background:'#c8a96e', border:'none', borderRadius:6, padding:'8px 20px', cursor:'pointer', color:'#0f0f0f', fontWeight:600 }}
            onClick={() => window.location.reload()}
          >
            Reload
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  // StrictMode removed — react-query v3 is not compatible with React 18 StrictMode
  <ErrorBoundary>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </ErrorBoundary>
);
