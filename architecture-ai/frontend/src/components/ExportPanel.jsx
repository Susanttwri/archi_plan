// frontend/src/components/ExportPanel.jsx
// Purpose: Export SVG, PDF, GLTF downloads

import PropTypes from 'prop-types';
import { Download, FileText, Box } from 'lucide-react';
import { buildScene } from './ThreeDViewer';
import { exportSceneToGLTF } from '../utils/exportGLTF';

export default function ExportPanel({ svg, gltfUrl, roomData, constraints, vastu, cost }) {
  const hasRooms = roomData && roomData.length > 0;

  const downloadGLTF = () => {
    if (!hasRooms) return;
    const { scene } = buildScene(roomData);
    exportSceneToGLTF(scene, 'archvastu-3d-model.glb').catch(() => {});
  };

  const downloadPDF = async () => {
    if (!constraints) return;
    try {
      const res = await fetch('/api/export-pdf', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          constraints,
          quality_tier: cost?.quality_tier || 'standard',
          city: cost?.city || 'bengaluru',
        }),
      });
      if (!res.ok) throw new Error(`PDF failed (${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'archvastu-report.pdf';
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      // Fall back to the text report if PDF service is unavailable.
      downloadReport();
    }
  };
  const downloadSVG = () => {
    if (!svg) return;
    const blob = new Blob([svg], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'archvastu-floorplan.svg';
    a.click();
    URL.revokeObjectURL(url);
  };

  const downloadReport = () => {
    const report = `
ArchVastu AI — Design Report
Generated: ${new Date().toLocaleString('en-IN')}

PROJECT SUMMARY
BHK: ${constraints?.bhk_label || 'N/A'}
Area: ${constraints?.total_area_sqft || 'N/A'} sqft
Orientation: ${constraints?.orientation || 'N/A'}

VASTU SCORE: ${vastu?.overall_score || 'N/A'}/100 — ${vastu?.grade || ''}

COST ESTIMATE: ${cost?.grand_total_formatted || 'N/A'}
EMI: ${cost?.emi_formatted || 'N/A'}

---
ArchVastu AI
    `.trim();
    const blob = new Blob([report], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'archvastu-report.txt';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="panel export-panel">
      <h3>Export & Download</h3>
      <div className="export-grid">
        <button type="button" className="export-btn" onClick={downloadSVG} disabled={!svg}>
          <Download size={24} />
          <span>Floor Plan SVG</span>
          <small>Vector format</small>
        </button>
        <button type="button" className="export-btn" onClick={downloadPDF} disabled={!constraints}>
          <FileText size={24} />
          <span>PDF Report</span>
          <small>Full design report</small>
        </button>
        <button
          type="button"
          className="export-btn"
          onClick={downloadGLTF}
          disabled={!hasRooms}
        >
          <Box size={24} />
          <span>3D Model GLB</span>
          <small>Open in Blender/Unity</small>
        </button>
      </div>
    </div>
  );
}

ExportPanel.propTypes = {
  svg: PropTypes.string,
  gltfUrl: PropTypes.string,
  roomData: PropTypes.array,
  constraints: PropTypes.object,
  vastu: PropTypes.object,
  cost: PropTypes.object,
};
