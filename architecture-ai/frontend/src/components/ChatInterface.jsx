// frontend/src/components/ChatInterface.jsx
// Purpose: Full conversational UI with history

import { useState, useRef, useEffect } from 'react';
import PropTypes from 'prop-types';
import ReactMarkdown from 'react-markdown';
import { Send, Copy, Mic } from 'lucide-react';
import { formatTimestamp } from '../utils/helpers';
import VoiceInput from './VoiceInput';

const SUGGESTIONS = [
  'Make master bedroom bigger',
  'Add a pooja room',
  'Change orientation to east',
  'Show cost for premium tier',
  'Generate 3 variants',
];

export default function ChatInterface({
  messages,
  onSend,
  onSuggestion,
  thinking,
  inputValue,
  onInputChange,
}) {
  const [showVoice, setShowVoice] = useState(false);
  const bottomRef = useRef(null);
  const [copied, setCopied] = useState(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, thinking]);

  const copyMessage = (text, id) => {
    navigator.clipboard.writeText(text);
    setCopied(id);
    setTimeout(() => setCopied(null), 2000);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (inputValue?.trim()) onSend(inputValue.trim());
  };

  return (
    <div className="chat-interface">
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="chat-welcome">
            <h3>Describe your dream home</h3>
            <p>Type or speak in English or Hinglish — e.g. &quot;3BHK south facing 1200 sqft with pooja room&quot;</p>
          </div>
        )}

        {messages.map((msg) => (
          <div key={msg.id} className={`message ${msg.role}`}>
            <div className="avatar">{msg.role === 'user' ? '👤' : '🏛'}</div>
            <div className="bubble">
              <div className="bubble-content">
                {msg.role === 'ai' ? (
                  <ReactMarkdown>{msg.content}</ReactMarkdown>
                ) : (
                  msg.content
                )}
              </div>
              <div className="bubble-meta">
                <span>{formatTimestamp(new Date(msg.timestamp))}</span>
                <button
                  type="button"
                  className="copy-btn"
                  onClick={() => copyMessage(msg.content, msg.id)}
                  title="Copy"
                >
                  <Copy size={12} /> {copied === msg.id ? 'Copied!' : ''}
                </button>
              </div>
            </div>
          </div>
        ))}

        {thinking && (
          <div className="message ai">
            <div className="avatar">🏛</div>
            <div className="bubble thinking">
              <span className="dot" /><span className="dot" /><span className="dot" />
            </div>
          </div>
        )}

        {messages.length > 0 && messages[messages.length - 1]?.role === 'ai' && !thinking && (
          <div className="suggestions">
            {SUGGESTIONS.map((s) => (
              <button key={s} type="button" className="suggestion-chip" onClick={() => onSuggestion?.(s)}>
                {s}
              </button>
            ))}
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {showVoice && (
        <VoiceInput
          onTranscription={(text) => onInputChange?.(text)}
          onCommand={(text) => { setShowVoice(false); onSend(text); }}
          disabled={thinking}
        />
      )}

      <form className="chat-input" onSubmit={handleSubmit}>
        <input
          type="text"
          value={inputValue || ''}
          onChange={(e) => onInputChange?.(e.target.value)}
          placeholder="Describe your home… (max 500 chars)"
          maxLength={500}
          disabled={thinking}
        />
        <span className="char-count">{(inputValue || '').length}/500</span>
        <button type="button" className="icon-btn" onClick={() => setShowVoice((v) => !v)} title="Voice">
          <Mic size={20} />
        </button>
        <button type="submit" className="send-btn" disabled={thinking || !inputValue?.trim()}>
          <Send size={20} />
        </button>
      </form>
    </div>
  );
}

ChatInterface.propTypes = {
  messages: PropTypes.array.isRequired,
  onSend: PropTypes.func.isRequired,
  onSuggestion: PropTypes.func,
  thinking: PropTypes.bool,
  inputValue: PropTypes.string,
  onInputChange: PropTypes.func,
};
