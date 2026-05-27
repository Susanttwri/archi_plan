// frontend/src/components/VoiceInput.jsx
// Purpose: Mic recording → Whisper transcription

import { useState } from 'react';
import PropTypes from 'prop-types';
import { Mic, MicOff, Square } from 'lucide-react';
import { useVoiceRecording } from '../hooks/useVoiceRecording';
import { useFloorPlanAPI } from '../hooks/useFloorPlanAPI';

export default function VoiceInput({ onTranscription, disabled }) {
  const { isRecording, duration, error, startRecording, stopRecording, formatDuration, setError } = useVoiceRecording();
  const { transcribe, loading } = useFloorPlanAPI();
  const [transcript, setTranscript] = useState('');

  const handleToggle = async () => {
    if (isRecording) {
      const blob = await stopRecording();
      if (blob) {
        try {
          const result = await transcribe(blob);
          setTranscript(result.text);
          onTranscription?.(result.text);
        } catch (err) {
          setError(err.message);
        }
      }
    } else {
      await startRecording();
    }
  };

  return (
    <div className="voice-input">
      <button
        type="button"
        className={`mic-btn ${isRecording ? 'recording' : ''}`}
        onClick={handleToggle}
        disabled={disabled || loading}
        aria-label={isRecording ? 'Stop recording' : 'Start recording'}
      >
        {isRecording ? <Square size={28} /> : <Mic size={28} />}
        {isRecording && <span className="pulse-ring" />}
      </button>

      {isRecording && (
        <div className="recording-status">
          <span className="rec-dot" />
          <span>Recording… {formatDuration(duration)}</span>
          <div className="waveform">
            {[...Array(5)].map((_, i) => (
              <span key={i} className="wave-bar" style={{ animationDelay: `${i * 0.1}s` }} />
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="voice-error">
          <MicOff size={16} />
          <p>{error}</p>
          <small>Enable microphone in browser settings and reload.</small>
        </div>
      )}

      {transcript && (
        <textarea
          className="transcript-area fade-in"
          value={transcript}
          onChange={(e) => {
            setTranscript(e.target.value);
            onTranscription?.(e.target.value);
          }}
          rows={3}
          placeholder="Transcription appears here…"
        />
      )}
    </div>
  );
}

VoiceInput.propTypes = {
  onTranscription: PropTypes.func,
  disabled: PropTypes.bool,
};
