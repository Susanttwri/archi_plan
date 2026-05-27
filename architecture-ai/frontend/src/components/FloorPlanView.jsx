// frontend/src/components/FloorPlanView.jsx
// Purpose: 2D SVG floor plan display + download

import { useRef } from 'react';
import PropTypes from 'prop-types';
import { Download } from 'lucide-react';

export default function FloorPlanView({ svg, roomData }) {
  const containerRef = useRef(null);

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

  const downloadPNG = async () => {
    if (!svg) return;
    const img = new Image();
    const blob = new Blob([svg], { type: 'image/svg+xml' });
    const url = URL.createObjectURL(blob);
    img.onload = () => {
      const canvas = document.createElement('canvas');
      canvas.width = 800;
      canvas.height = 600;
      const ctx = canvas.getContext('2d');
      ctx.fillStyle = '#1a1a1a';
      ctx.fillRect(0, 0, 800, 600);
      ctx.drawImage(img, 0, 0);
      canvas.toBlob((pngBlob) => {
        const pngUrl = URL.createObjectURL(pngBlob);
        const a = document.createElement('a');
        a.href = pngUrl;
        a.download = 'archvastu-floorplan.png';
        a.click();
        URL.revokeObjectURL(pngUrl);
        URL.revokeObjectURL(url);
      });
    };
    img.src = url;
  };

  if (!svg) {
    return (
      <div className="panel floor-plan empty">
        <p>Floor plan will appear here after generation.</p>
      </div>
    );
  }

  return (
    <div className="panel floor-plan" ref={containerRef}>
      <div className="panel-header">
        <h3>2D Floor Plan</h3>
        <div className="actions">
          <button type="button" onClick={downloadSVG} title="Download SVG"><Download size={16} /> SVG</button>
          <button type="button" onClick={downloadPNG} title="Download PNG"><Download size={16} /> PNG</button>
        </div>
      </div>
      <div className="svg-container" dangerouslySetInnerHTML={{ __html: svg }} />
      {roomData?.length > 0 && (
        <div className="room-list">
          <h4>Rooms</h4>
          {roomData.map((r) => (
            <div key={r.id} className="room-row">
              <span>{r.name}</span>
              <span>{r.area_sqft} sqft</span>
              <span className="zone">{r.zone}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

FloorPlanView.propTypes = {
  svg: PropTypes.string,
  roomData: PropTypes.array,
};
