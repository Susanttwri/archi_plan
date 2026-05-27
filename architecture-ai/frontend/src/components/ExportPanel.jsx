// frontend/src/components/ExportPanel.jsx
// Purpose: Export SVG, PDF, GLTF downloads

import PropTypes from 'prop-types';
import { Download, FileText, Box } from 'lucide-react';

export default function ExportPanel({ svg, gltfUrl, constraints, vastu, cost }) {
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
ArchVastu AI | BIS685 | Atria Institute of Technology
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
        <button type="button" className="export-btn" onClick={downloadReport} disabled={!constraints}>
          <FileText size={24} />
          <span>Design Report</span>
          <small>Text summary</small>
        </button>
        <button
          type="button"
          className="export-btn"
          onClick={() => gltfUrl && window.open(gltfUrl)}
          disabled={!gltfUrl}
        >
          <Box size={24} />
          <span>3D Model GLTF</span>
          <small>3D walkthrough</small>
        </button>
      </div>
    </div>
  );
}

ExportPanel.propTypes = {
  svg: PropTypes.string,
  gltfUrl: PropTypes.string,
  constraints: PropTypes.object,
  vastu: PropTypes.object,
  cost: PropTypes.object,
};
