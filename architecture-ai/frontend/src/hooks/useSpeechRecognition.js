// frontend/src/hooks/useSpeechRecognition.js
// Purpose: Browser-native speech-to-text via the Web Speech API.
// Works in Chrome/Edge with no backend, no Whisper, no ffmpeg.

import { useCallback, useEffect, useRef, useState } from 'react';

function getRecognition() {
  if (typeof window === 'undefined') return null;
  return window.SpeechRecognition || window.webkitSpeechRecognition || null;
}

/**
 * Live speech recognition hook.
 * @param {object}   opts
 * @param {string}   opts.lang     BCP-47 language tag (default en-IN)
 * @param {function} opts.onResult called with the full accumulated transcript
 */
export function useSpeechRecognition({ lang = 'en-IN', onResult } = {}) {
  const SR = getRecognition();
  const supported = !!SR;

  const [listening, setListening] = useState(false);
  const [interim, setInterim] = useState('');
  const [error, setError] = useState(null);

  const recRef = useRef(null);
  const finalRef = useRef('');
  const onResultRef = useRef(onResult);
  onResultRef.current = onResult;

  const stop = useCallback(() => {
    try { recRef.current?.stop(); } catch { /* noop */ }
    setListening(false);
  }, []);

  const start = useCallback(() => {
    setError(null);
    if (!SR) {
      setError('Voice input is not supported here. Use Chrome or Edge.');
      return;
    }
    // Tear down any previous instance.
    try { recRef.current?.abort(); } catch { /* noop */ }

    const rec = new SR();
    rec.lang = lang;
    rec.continuous = true;
    rec.interimResults = true;
    rec.maxAlternatives = 1;
    finalRef.current = '';

    rec.onresult = (e) => {
      let interimText = '';
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const chunk = e.results[i][0].transcript;
        if (e.results[i].isFinal) finalRef.current += chunk + ' ';
        else interimText += chunk;
      }
      setInterim(interimText);
      const full = (finalRef.current + interimText).trim();
      if (full) onResultRef.current?.(full);
    };

    rec.onerror = (e) => {
      if (e.error === 'not-allowed' || e.error === 'service-not-allowed') {
        setError('Microphone permission denied. Allow mic access in the browser and reload.');
      } else if (e.error === 'no-speech') {
        setError('No speech detected — please try speaking again.');
      } else if (e.error === 'audio-capture') {
        setError('No microphone found. Connect a mic and retry.');
      } else if (e.error !== 'aborted') {
        setError(`Voice error: ${e.error}`);
      }
      setListening(false);
    };

    rec.onend = () => {
      setListening(false);
      setInterim('');
    };

    recRef.current = rec;
    try {
      rec.start();
      setListening(true);
    } catch {
      // start() throws if called while already running — ignore.
    }
  }, [SR, lang]);

  useEffect(() => () => { try { recRef.current?.abort(); } catch { /* noop */ } }, []);

  return { supported, listening, interim, error, start, stop, setError };
}
