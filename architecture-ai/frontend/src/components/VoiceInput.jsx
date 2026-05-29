// frontend/src/components/VoiceInput.jsx
// Purpose: Voice command input using the browser-native Web Speech API.

import { useState, useRef } from 'react';
import PropTypes from 'prop-types';
import { Mic, MicOff, Square } from 'lucide-react';
import { useSpeechRecognition } from '../hooks/useSpeechRecognition';

export default function VoiceInput({ onTranscription, onCommand, disabled }) {
  const [finalText, setFinalText] = useState('');
  const latestRef = useRef('');

  const { supported, listening, interim, error, start, stop } = useSpeechRecognition({
    lang: 'en-IN',
    onResult: (text) => {
      latestRef.current = text;
      setFinalText(text);
      onTranscription?.(text);
    },
  });

  const handleToggle = () => {
    if (listening) {
      stop();
      const cmd = latestRef.current.trim();
      if (cmd) onCommand?.(cmd);
    } else {
      setFinalText('');
      latestRef.current = '';
      start();
    }
  };

  if (!supported) {
    return (
      <div className="voice-input">
        <div className="voice-error">
          <MicOff size={16} />
          <p>Voice input is not supported in this browser.</p>
          <small>Please use Google Chrome or Microsoft Edge for voice commands.</small>
        </div>
      </div>
    );
  }

  return (
    <div className="voice-input">
      <button
        type="button"
        className={`mic-btn ${listening ? 'recording' : ''}`}
        onClick={handleToggle}
        disabled={disabled}
        aria-label={listening ? 'Stop listening' : 'Start voice command'}
        title={listening ? 'Stop listening' : 'Speak your home description'}
      >
        {listening ? <Square size={28} /> : <Mic size={28} />}
        {listening && <span className="pulse-ring" />}
      </button>

      {listening && (
        <div className="recording-status">
          <span className="rec-dot" />
          <span>Listening… tap mic again to generate</span>
          <div className="waveform">
            {[...Array(5)].map((_, i) => (
              <span key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
            ))}
          </div>
        </div>
      )}

      {(finalText || interim) && (
        <div className="transcript-area" style={{ minHeight: 'auto' }}>
          {finalText}
          {interim && <span style={{ opacity: 0.55 }}> {interim}</span>}
        </div>
      )}

      {!listening && !finalText && !error && (
        <p className="empty-text" style={{ fontSize: '0.78rem' }}>
          Tap the mic and say e.g. &quot;3 BHK south facing 1200 square feet with pooja room&quot;
        </p>
      )}

      {error && (
        <div className="voice-error">
          <MicOff size={16} />
          <p>{error}</p>
        </div>
      )}
    </div>
  );
}

VoiceInput.propTypes = {
  onTranscription: PropTypes.func,
  onCommand: PropTypes.func,
  disabled: PropTypes.bool,
};
