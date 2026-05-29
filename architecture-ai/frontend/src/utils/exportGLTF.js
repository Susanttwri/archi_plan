// frontend/src/utils/exportGLTF.js
// Purpose: Export a Three.js scene to a downloadable .glb (binary GLTF) file.

import { GLTFExporter } from 'three/examples/jsm/exporters/GLTFExporter.js';

/**
 * Export a Three.js scene to a .glb file and trigger a browser download.
 * @param {THREE.Object3D} scene    The scene/object to export
 * @param {string}         filename Output filename
 * @returns {Promise<void>}
 */
export function exportSceneToGLTF(scene, filename = 'archvastu-3d-model.glb') {
  return new Promise((resolve, reject) => {
    if (!scene) { reject(new Error('No 3D scene to export')); return; }
    const exporter = new GLTFExporter();
    exporter.parse(
      scene,
      (result) => {
        const blob = result instanceof ArrayBuffer
          ? new Blob([result], { type: 'model/gltf-binary' })
          : new Blob([JSON.stringify(result, null, 2)], { type: 'model/gltf+json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = filename;
        a.click();
        URL.revokeObjectURL(url);
        resolve();
      },
      (err) => reject(err),
      { binary: true, onlyVisible: true }
    );
  });
}
