// frontend/src/hooks/useFloorPlanAPI.js
// Purpose: Custom hook for all backend API calls

import { useCallback, useState } from 'react';
import axios from 'axios';
import { DEMO_RESPONSES } from '../utils/helpers';

const api = axios.create({ baseURL: '/api', timeout: 60000 });

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const msg = err.response?.data?.detail || err.message;
    return Promise.reject(new Error(typeof msg === 'object' ? JSON.stringify(msg) : msg));
  }
);

/**
 * Hook wrapping all ArchVastu backend API calls.
 */
export function useFloorPlanAPI() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const run = useCallback(async (fn, offlineFallback = null) => {
    setLoading(true);
    setError(null);
    try {
      return await fn();
    } catch (err) {
      if (offlineFallback) return offlineFallback();
      setError(err.message);
      throw err;
    } finally {
      setLoading(false);
    }
  }, []);

  const extractConstraints = useCallback((text) =>
    run(() => api.post('/extract-constraints', { text }).then((r) => r.data)), [run]);

  const transcribe = useCallback((audioBlob) => {
    const form = new FormData();
    form.append('audio', audioBlob, 'recording.webm');
    return run(() => api.post('/transcribe', form).then((r) => r.data));
  }, [run]);

  const generateFloorplan = useCallback((constraints, variation = 0) =>
    run(() => api.post('/generate-floorplan', { constraints, vastu_mode: true, variation }).then((r) => r.data)), [run]);

  const vastuCheck = useCallback((constraints, roomPositions) =>
    run(() => api.post('/vastu-check', { constraints, room_positions: roomPositions }).then((r) => r.data)), [run]);

  const estimateCost = useCallback((constraints, tier = 'standard', city = 'bengaluru') =>
    run(() => api.post('/estimate-cost', { constraints, quality_tier: tier, city }).then((r) => r.data)), [run]);

  const refine = useCallback((previousConstraints, userMessage) =>
    run(() => api.post('/refine', { previous_constraints: previousConstraints, user_message: userMessage }).then((r) => r.data)), [run]);

  const generate3D = useCallback((svg, constraints) =>
    run(() => api.post('/generate-3d', { svg, constraints }).then((r) => r.data)), [run]);

  const getHistory = useCallback(() =>
    run(() => api.get('/history').then((r) => r.data)), [run]);

  const deleteHistory = useCallback((id) =>
    run(() => api.delete(`/history/${id}`).then((r) => r.data)), [run]);

  const renameHistory = useCallback((id, name) =>
    run(() => api.patch(`/history/${id}/name`, { name }).then((r) => r.data)), [run]);

  const healthCheck = useCallback(() =>
    api.get('/health').then((r) => r.data).catch(() => ({ status: 'offline' })), []);

  const runDemo = useCallback(async (caseKey = 'case1') => {
    const demo = DEMO_RESPONSES[caseKey];
    return {
      constraints: { ...demo.constraints, kitchen: true, living_room: true, style: 'modern', validation_errors: [], validation_warnings: [], confidence_score: 0.9, adjacency_rules: [] },
      vastu: { overall_score: demo.vastu_score, grade: 'Good (70-84)', compliant_rules: [], violations: [], warnings: [], recommendations: [], room_wise_analysis: {} },
      cost: { grand_total_inr: demo.cost, grand_total_formatted: `₹${demo.cost.toLocaleString('en-IN')}`, line_items: [], structure_subtotal: 0, finishing_subtotal: 0, fixtures_subtotal: 0, cost_per_sqft: 0, quality_tier: 'standard', city: 'bengaluru', emi_monthly_inr: 0, emi_formatted: '', tier_comparison: {} },
    };
  }, []);

  return {
    loading,
    error,
    extractConstraints,
    transcribe,
    generateFloorplan,
    vastuCheck,
    estimateCost,
    refine,
    generate3D,
    getHistory,
    deleteHistory,
    renameHistory,
    healthCheck,
    runDemo,
  };
}
