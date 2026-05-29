// frontend/src/components/ThreeDViewer.jsx
// Purpose: Realistic top-down 3D floor plan — textured floors + furniture
// Reference: isometric architectural visualization style

import { useEffect, useRef, useState, useCallback } from 'react';
import PropTypes from 'prop-types';
import * as THREE from 'three';
import { RotateCcw, Eye, Box, Maximize2, Layers, Download } from 'lucide-react';
import { exportSceneToGLTF } from '../utils/exportGLTF';

// ── Coordinate mapping ─────────────────────────────────────────
const SVG_W  = 800;
const SVG_H  = 600;
const SCALE  = 0.022;
const WALL_H = 2.8;
const SLAB   = 0.12;
const WALL_T = 0.14;

// ── Material palette ───────────────────────────────────────────
function mat(color, roughness = 0.75, metalness = 0) {
  return new THREE.MeshStandardMaterial({ color, roughness, metalness });
}

const M = {
  wall:       mat(0xf0ebe4, 0.9),
  wallInner:  mat(0xe8e2db, 0.9),
  floor_wood: mat(0xc8a46a, 0.8),
  floor_tile: mat(0xcfd8dc, 0.5, 0.1),
  floor_marble:mat(0xe8e4de,0.4,0.05),
  floor_terrace:mat(0xb0c4b1,0.85),
  floor_pooja:mat(0xf5e6c8,0.6),
  ceiling:    mat(0xf8f6f2, 0.95),
  bed_frame:  mat(0x8b6f47, 0.8),
  bed_sheet:  mat(0xdce8f0, 0.9),
  pillow:     mat(0xfafafa, 0.95),
  sofa:       mat(0x607d8b, 0.85),
  sofa_leg:   mat(0x4a3728, 0.7),
  table_top:  mat(0xa0785a, 0.7),
  table_leg:  mat(0x6d4c2a, 0.8),
  wardrobe:   mat(0x8d6748, 0.8),
  toilet:     mat(0xf5f5f5, 0.4, 0.05),
  sink:       mat(0xeeeeee, 0.3, 0.1),
  tap:        mat(0xcccccc, 0.2, 0.6),
  counter:    mat(0xd4c5b0, 0.7),
  stove:      mat(0x3a3a3a, 0.5, 0.3),
  stove_ring: mat(0x222222, 0.6),
  plant_pot:  mat(0x8d6e63, 0.9),
  plant_leaf: mat(0x4caf50, 0.85),
  tv_unit:    mat(0x37474f, 0.7),
  tv_screen:  mat(0x1a1a1a, 0.1, 0.2),
  door_frame: mat(0x9e8060, 0.75),
  window_frame:mat(0xd0cac0,0.5,0.1),
  altar:      mat(0xffcc80, 0.6),
};

// ── Floor material per room type ───────────────────────────────
function floorMat(type) {
  const map = {
    living_room:    M.floor_wood,
    master_bedroom: M.floor_wood,
    bedroom:        M.floor_wood,
    bathroom:       M.floor_tile,
    kitchen:        M.floor_tile,
    pooja_room:     M.floor_pooja,
    balcony:        M.floor_terrace,
    dining:         M.floor_wood,
    entrance:       M.floor_marble,
  };
  return (map[type] || M.floor_wood).clone();
}

// ── Geometry helpers ───────────────────────────────────────────
function box(w, h, d, material) {
  const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
  m.castShadow = true; m.receiveShadow = true;
  return m;
}
function cyl(rt, rb, h, segs, material) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(rt, rb, h, segs), material);
  m.castShadow = true;
  return m;
}
function sph(r, material) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(r, 10, 10), material);
  m.castShadow = true;
  return m;
}

// ── Furniture builders ─────────────────────────────────────────
function makeBed(w, d, isMaster) {
  const g = new THREE.Group();
  const bw = isMaster ? w * 0.72 : w * 0.65;
  const bd = d * 0.75;
  // Frame
  const frame = box(bw, 0.28, bd, M.bed_frame.clone());
  frame.position.set(0, 0.14, -d * 0.07);
  g.add(frame);
  // Mattress
  const matt = box(bw - 0.06, 0.12, bd - 0.06, M.bed_sheet.clone());
  matt.position.set(0, 0.34, -d * 0.07);
  g.add(matt);
  // Pillows
  const np = isMaster ? 2 : 1;
  const pw = bw / (np + 1);
  for (let i = 0; i < np; i++) {
    const pill = box(pw * 0.55, 0.08, bd * 0.22, M.pillow.clone());
    pill.position.set(-bw/2 + pw*(i+1), 0.47, -d * 0.07 - bd*0.27);
    g.add(pill);
  }
  // Headboard
  const hb = box(bw, 0.55, 0.08, M.bed_frame.clone());
  hb.position.set(0, 0.42, -d*0.07 - bd/2 - 0.04);
  g.add(hb);
  return g;
}

function makeSofa(w, d) {
  const g = new THREE.Group();
  const sw = Math.min(w * 0.75, 1.8);
  // Base
  const base = box(sw, 0.22, d * 0.5, M.sofa.clone());
  base.position.set(0, 0.11, 0);
  g.add(base);
  // Back
  const back = box(sw, 0.42, 0.18, M.sofa.clone());
  back.position.set(0, 0.40, -d*0.25 + 0.09);
  g.add(back);
  // Arms
  [-1,1].forEach(side => {
    const arm = box(0.16, 0.32, d*0.5, M.sofa.clone());
    arm.position.set(side*(sw/2 + 0.08), 0.27, 0);
    g.add(arm);
  });
  // Legs
  [[-1,-1],[1,-1],[-1,1],[1,1]].forEach(([sx,sz]) => {
    const leg = box(0.06,0.08,0.06, M.sofa_leg.clone());
    leg.position.set(sx*(sw/2-0.12), 0, sz*(d*0.25-0.1));
    g.add(leg);
  });
  return g;
}

function makeCoffeeTable(w, d) {
  const g = new THREE.Group();
  const tw = Math.min(w*0.35, 0.8), td = Math.min(d*0.3, 0.45);
  const top = box(tw, 0.05, td, M.table_top.clone());
  top.position.set(0, 0.38, 0);
  g.add(top);
  [[-1,-1],[1,-1],[-1,1],[1,1]].forEach(([sx,sz])=>{
    const l = box(0.04,0.38,0.04, M.table_leg.clone());
    l.position.set(sx*(tw/2-0.06), 0.19, sz*(td/2-0.06));
    g.add(l);
  });
  return g;
}

function makeDiningTable(w, d) {
  const g = new THREE.Group();
  const tw = Math.min(w*0.5,1.0), td = Math.min(d*0.45, 0.7);
  const top = box(tw, 0.06, td, M.table_top.clone());
  top.position.set(0, 0.72, 0);
  g.add(top);
  [[-1,-1],[1,-1],[-1,1],[1,1]].forEach(([sx,sz])=>{
    const l = box(0.05,0.72,0.05, M.table_leg.clone());
    l.position.set(sx*(tw/2-0.08), 0.36, sz*(td/2-0.08));
    g.add(l);
  });
  // Chairs
  const chairs = [{x:-tw/2-0.22,z:0},{x:tw/2+0.22,z:0},{x:0,z:-td/2-0.2},{x:0,z:td/2+0.2}];
  chairs.forEach(({x,z})=>{
    if(Math.abs(x)>tw/2+0.05 || Math.abs(z)>td/2+0.05){
      const cs = box(0.38,0.08,0.38, M.sofa.clone());
      cs.position.set(x, 0.42, z);
      g.add(cs);
      const cb = box(0.38,0.35,0.06, M.sofa.clone());
      cb.position.set(x, 0.67, z + Math.sign(z||0.1)*0.16);
      g.add(cb);
    }
  });
  return g;
}

function makeToilet(rw, rd) {
  const g = new THREE.Group();
  const b = box(0.38,0.34,0.55, M.toilet.clone());
  b.position.set(0, 0.17, 0);
  g.add(b);
  const seat = box(0.38,0.06,0.44, M.toilet.clone());
  seat.position.set(0, 0.37, 0.03);
  g.add(seat);
  const tank = box(0.34,0.28,0.18, M.toilet.clone());
  tank.position.set(0, 0.44, -0.22);
  g.add(tank);
  return g;
}

function makeSink(rw) {
  const g = new THREE.Group();
  const base = box(0.5,0.84,0.26, M.counter.clone());
  base.position.set(0, 0.42, 0);
  g.add(base);
  const basin = box(0.38,0.06,0.28, M.sink.clone());
  basin.position.set(0, 0.86, 0);
  g.add(basin);
  const tap = box(0.03,0.18,0.03, M.tap.clone());
  tap.position.set(0, 1.0, -0.06);
  g.add(tap);
  const spout = box(0.12,0.03,0.03, M.tap.clone());
  spout.position.set(0.06, 1.08, -0.06);
  g.add(spout);
  return g;
}

function makeKitchenCounter(rw, rd) {
  const g = new THREE.Group();
  const cw = Math.min(rw * 0.75, 2.0);
  const cd = Math.min(rd * 0.32, 0.6);
  // Counter body
  const body = box(cw, 0.88, cd, M.counter.clone());
  body.position.set(0, 0.44, 0);
  g.add(body);
  // Countertop
  const top = box(cw+0.04, 0.06, cd+0.04, M.sink.clone());
  top.position.set(0, 0.91, 0);
  g.add(top);
  // Stove (2 burners)
  const stove = box(cw*0.45, 0.04, cd*0.6, M.stove.clone());
  stove.position.set(cw*0.15, 0.95, 0);
  g.add(stove);
  [-0.1,0.1].forEach(ox => {
    const ring = cyl(0.07,0.07,0.02,16, M.stove_ring.clone());
    ring.position.set(cw*0.15+ox, 0.97, 0);
    g.add(ring);
  });
  // Sink area
  const sinkBasin = box(cw*0.28,0.06,cd*0.55, M.sink.clone());
  sinkBasin.position.set(-cw*0.25, 0.92, 0);
  g.add(sinkBasin);
  return g;
}

function makeWardrobe(rw, rd) {
  const g = new THREE.Group();
  const ww = Math.min(rw*0.55, 1.4);
  const wb = box(ww, WALL_H*0.7, 0.5, M.wardrobe.clone());
  wb.position.set(0, WALL_H*0.35, 0);
  g.add(wb);
  // Door lines
  const dl = box(0.02, WALL_H*0.68, 0.02, mat(0x6d4c2a));
  dl.position.set(0, WALL_H*0.35, 0.26);
  g.add(dl);
  return g;
}

function makeTVUnit(rw) {
  const g = new THREE.Group();
  const uw = Math.min(rw*0.55,1.6);
  const unit = box(uw, 0.42, 0.38, M.tv_unit.clone());
  unit.position.set(0, 0.21, 0);
  g.add(unit);
  const screen = box(uw*0.78, uw*0.44, 0.06, M.tv_screen.clone());
  screen.position.set(0, 0.55 + uw*0.22, 0.1);
  g.add(screen);
  return g;
}

function makePlant() {
  const g = new THREE.Group();
  const pot = cyl(0.12,0.1,0.22,8, M.plant_pot.clone());
  pot.position.set(0, 0.11, 0);
  g.add(pot);
  const leaves = sph(0.26, M.plant_leaf.clone());
  leaves.position.set(0, 0.48, 0);
  g.add(leaves);
  return g;
}

function makeAltar() {
  const g = new THREE.Group();
  const base = box(0.55, 0.95, 0.32, M.altar.clone());
  base.position.set(0, 0.475, 0);
  g.add(base);
  const top = box(0.5, 0.08, 0.28, mat(0xffd54f));
  top.position.set(0, 0.97, 0);
  g.add(top);
  const dome = sph(0.1, mat(0xffb300));
  dome.position.set(0, 1.12, 0);
  g.add(dome);
  return g;
}

// ── Place furniture in a room ──────────────────────────────────
function addFurniture(scene, room, cx, cz, rw, rd) {
  let grp = null;
  const t = room.type;

  if (t === 'master_bedroom' || t === 'bedroom') {
    const isMaster = t === 'master_bedroom';
    grp = makeBed(rw, rd, isMaster);
    grp.position.set(cx, SLAB, cz - rd*0.1);
    scene.add(grp);
    if (isMaster || rw > 0.8) {
      const w = makeWardrobe(rw, rd);
      w.position.set(cx + rw*0.28, SLAB, cz + rd*0.35);
      scene.add(w);
    }
    if (isMaster) {
      const p = makePlant();
      p.position.set(cx - rw*0.32, SLAB, cz - rd*0.32);
      scene.add(p);
    }
  } else if (t === 'living_room') {
    const sf = makeSofa(rw, rd);
    sf.position.set(cx, SLAB, cz + rd*0.05);
    scene.add(sf);
    const ct = makeCoffeeTable(rw, rd);
    ct.position.set(cx, SLAB, cz - rd*0.18);
    scene.add(ct);
    const tv = makeTVUnit(rw);
    tv.position.set(cx, SLAB, cz - rd*0.38);
    scene.add(tv);
    const p = makePlant();
    p.position.set(cx + rw*0.35, SLAB, cz + rd*0.3);
    scene.add(p);
  } else if (t === 'kitchen') {
    const kc = makeKitchenCounter(rw, rd);
    kc.position.set(cx, SLAB, cz + rd*0.28);
    scene.add(kc);
  } else if (t === 'bathroom') {
    const tl = makeToilet(rw, rd);
    tl.position.set(cx - rw*0.2, SLAB, cz + rd*0.22);
    scene.add(tl);
    const sk = makeSink(rw);
    sk.position.set(cx + rw*0.18, SLAB, cz + rd*0.22);
    scene.add(sk);
  } else if (t === 'dining') {
    const dt = makeDiningTable(rw, rd);
    dt.position.set(cx, SLAB, cz);
    scene.add(dt);
  } else if (t === 'pooja_room') {
    const al = makeAltar();
    al.position.set(cx, SLAB, cz - rd*0.2);
    scene.add(al);
    const p = makePlant();
    p.position.set(cx + rw*0.2, SLAB, cz - rd*0.2);
    scene.add(p);
  }
}

// ── Build full scene ───────────────────────────────────────────
export function buildScene(roomData) {
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x1a1a2e);
  scene.fog = new THREE.FogExp2(0x1a1a2e, 0.018);

  // Ground plane
  const ground = new THREE.Mesh(
    new THREE.PlaneGeometry(50, 50),
    mat(0x111118, 1)
  );
  ground.rotation.x = -Math.PI / 2;
  ground.receiveShadow = true;
  scene.add(ground);

  // Subtle grid
  const grid = new THREE.GridHelper(50, 50, 0x1e1e2a, 0x1a1a24);
  grid.position.y = 0.001;
  scene.add(grid);

  if (!roomData || roomData.length === 0) {
    // Spinning placeholder
    const geo = new THREE.OctahedronGeometry(1.4, 0);
    const mat2 = new THREE.MeshBasicMaterial({ color: 0xc8a96e, wireframe: true });
    const spin = new THREE.Mesh(geo, mat2);
    spin.position.set(0, 2, 0);
    spin.userData.isSpin = true;
    scene.add(spin);
    return { scene, meshes: [], spinMesh: spin };
  }

  const meshes = [];

  roomData.forEach((room) => {
    const cx  = (room.x + room.width  / 2 - SVG_W / 2) * SCALE;
    const cz  = (room.y + room.height / 2 - SVG_H / 2) * SCALE;
    const rw  = room.width  * SCALE;
    const rd  = room.height * SCALE;

    // Floor
    const floorM = floorMat(room.type);
    const floor = new THREE.Mesh(
      new THREE.BoxGeometry(rw - 0.03, SLAB, rd - 0.03),
      floorM
    );
    floor.position.set(cx, SLAB / 2, cz);
    floor.receiveShadow = true;
    floor.userData.roomId = room.id;
    scene.add(floor);
    meshes.push({ room, cx, cz, rw, rd, floor });

    // Walls — thin panels on all 4 sides
    const wallColor = room.type === 'bathroom' || room.type === 'kitchen'
      ? M.wallInner : M.wall;

    const wallDefs = [
      { pos: [0, 0, -rd/2], size: [rw, WALL_H, WALL_T] },
      { pos: [0, 0,  rd/2], size: [rw, WALL_H, WALL_T] },
      { pos: [-rw/2, 0, 0], size: [WALL_T, WALL_H, rd] },
      { pos: [ rw/2, 0, 0], size: [WALL_T, WALL_H, rd] },
    ];
    wallDefs.forEach(({ pos, size }) => {
      const w = new THREE.Mesh(
        new THREE.BoxGeometry(...size.map(s => s - 0.02)),
        wallColor.clone()
      );
      w.position.set(cx + pos[0], SLAB + WALL_H / 2, cz + pos[2]);
      w.castShadow = w.receiveShadow = true;
      w.userData.roomId = room.id;
      scene.add(w);
    });

    // Door — a real wooden door leaf with frame + handle on the front wall.
    const doorW = Math.min(rw * 0.30, 0.95);
    const doorH = Math.min(WALL_H * 0.78, 2.1);
    const doorZ = cz + rd / 2;

    const doorFrame = new THREE.Mesh(
      new THREE.BoxGeometry(doorW + 0.14, doorH + 0.12, WALL_T + 0.05),
      new THREE.MeshStandardMaterial({ color: 0x5b4226, roughness: 0.7 })
    );
    doorFrame.position.set(cx, SLAB + (doorH + 0.12) / 2, doorZ);
    scene.add(doorFrame);

    const doorLeaf = new THREE.Mesh(
      new THREE.BoxGeometry(doorW, doorH, WALL_T + 0.08),
      new THREE.MeshStandardMaterial({ color: 0x8a5a2b, roughness: 0.5, metalness: 0.05 })
    );
    doorLeaf.position.set(cx, SLAB + doorH / 2, doorZ);
    doorLeaf.castShadow = true;
    scene.add(doorLeaf);

    const handle = new THREE.Mesh(
      new THREE.SphereGeometry(0.05, 10, 10),
      new THREE.MeshStandardMaterial({ color: 0xe8d28a, metalness: 0.85, roughness: 0.25 })
    );
    handle.position.set(cx + doorW * 0.34, SLAB + doorH * 0.5, doorZ + (WALL_T + 0.08) * 0.5);
    scene.add(handle);

    // Window — translucent glass pane with frame on the back wall (skip bathrooms).
    if (room.type !== 'bathroom' && rw > 1.6) {
      const winW = Math.min(rw * 0.48, 1.7);
      const winH = Math.min(WALL_H * 0.4, 1.1);
      const winY = SLAB + WALL_H * 0.55;
      const winZ = cz - rd / 2;

      const winFrame = new THREE.Mesh(
        new THREE.BoxGeometry(winW + 0.12, winH + 0.12, WALL_T * 0.6),
        new THREE.MeshStandardMaterial({ color: 0xece8e0, roughness: 0.6 })
      );
      winFrame.position.set(cx, winY, winZ);
      scene.add(winFrame);

      const glass = new THREE.Mesh(
        new THREE.BoxGeometry(winW, winH, WALL_T * 0.35),
        new THREE.MeshStandardMaterial({
          color: 0x9fd4ef, transparent: true, opacity: 0.45,
          roughness: 0.1, metalness: 0.1, emissive: 0x244a66, emissiveIntensity: 0.18,
        })
      );
      glass.position.set(cx, winY, winZ - 0.01);
      scene.add(glass);

      const mullion = new THREE.Mesh(
        new THREE.BoxGeometry(0.04, winH, WALL_T * 0.62),
        new THREE.MeshStandardMaterial({ color: 0xece8e0 })
      );
      mullion.position.set(cx, winY, winZ);
      scene.add(mullion);
    }

    // Ceiling (very transparent)
    const ceil = new THREE.Mesh(
      new THREE.BoxGeometry(rw - 0.03, 0.06, rd - 0.03),
      new THREE.MeshStandardMaterial({ color: 0xf8f6f2, transparent: true, opacity: 0.12 })
    );
    ceil.position.set(cx, SLAB + WALL_H + 0.03, cz);
    scene.add(ceil);

    // Furniture
    addFurniture(scene, room, cx, cz, rw, rd);
  });

  // Staircase for larger / duplex-scale homes (proxy: many rooms).
  if (roomData.length >= 7) {
    const anchor = roomData.find((r) => r.type === 'living_room') || roomData[0];
    const sx = (anchor.x + anchor.width / 2 - SVG_W / 2) * SCALE;
    const sz = (anchor.y + anchor.height / 2 - SVG_H / 2) * SCALE;
    addStaircase(scene, sx, sz);
  }

  return { scene, meshes, spinMesh: null };
}

// ── Staircase (steps + railing) ────────────────────────────────
function addStaircase(scene, x, z) {
  const steps = 9;
  const stepW = 1.0, stepD = 0.26;
  const stepH = WALL_H / steps;
  const woodMat = new THREE.MeshStandardMaterial({ color: 0x7a5230, roughness: 0.6 });
  for (let i = 0; i < steps; i++) {
    const s = new THREE.Mesh(new THREE.BoxGeometry(stepW, stepH, stepD), woodMat.clone());
    s.position.set(x, SLAB + stepH / 2 + i * stepH, z - i * stepD);
    s.castShadow = s.receiveShadow = true;
    scene.add(s);
  }
  // Simple railing on one side
  const railMat = new THREE.MeshStandardMaterial({ color: 0x4a3520, roughness: 0.5 });
  const rail = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.06, steps * stepD), railMat);
  rail.position.set(x + stepW / 2, SLAB + WALL_H * 0.55, z - (steps * stepD) / 2 + stepD / 2);
  rail.rotation.x = Math.atan2(WALL_H, steps * stepD);
  scene.add(rail);
}

// ── Minimal orbit controls ─────────────────────────────────────
function createControls(camera, canvas, onChange) {
  let down = false, btn = 0;
  let prev = { x: 0, y: 0 };
  let sph  = { theta: Math.PI / 4, phi: 0.72, r: 16 };
  let tgt  = new THREE.Vector3(0, 0.5, 0);

  function sync() {
    sph.phi = Math.max(0.08, Math.min(1.55, sph.phi));
    sph.r   = Math.max(3, Math.min(45, sph.r));
    camera.position.set(
      tgt.x + sph.r * Math.sin(sph.phi) * Math.sin(sph.theta),
      tgt.y + sph.r * Math.cos(sph.phi),
      tgt.z + sph.r * Math.sin(sph.phi) * Math.cos(sph.theta)
    );
    camera.lookAt(tgt);
    onChange?.();
  }
  sync();

  canvas.addEventListener('pointerdown', e => {
    down = true; btn = e.button;
    prev = { x: e.clientX, y: e.clientY };
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (!down) return;
    const dx = e.clientX - prev.x, dy = e.clientY - prev.y;
    if (btn === 2) {
      const right = new THREE.Vector3();
      right.crossVectors(
        new THREE.Vector3().subVectors(tgt, camera.position).normalize(),
        camera.up
      ).normalize();
      tgt.addScaledVector(right, -dx * 0.012);
      tgt.addScaledVector(camera.up, dy * 0.012);
    } else {
      sph.theta -= dx * 0.007;
      sph.phi   += dy * 0.007;
    }
    prev = { x: e.clientX, y: e.clientY };
    sync();
  });
  canvas.addEventListener('pointerup', () => { down = false; });
  canvas.addEventListener('wheel', e => { sph.r += e.deltaY * 0.018; sync(); e.preventDefault(); }, { passive: false });
  canvas.addEventListener('contextmenu', e => e.preventDefault());

  return {
    setPreset(p) {
      tgt.set(0, 0.5, 0);
      if (p === 'top')   { sph.phi = 0.08; sph.r = 22; sph.theta = Math.PI/4; }
      else if (p==='front') { sph.theta=0; sph.phi=0.6; sph.r=16; }
      else if (p==='iso')   { sph.theta=Math.PI/4; sph.phi=Math.PI/5; sph.r=20; }
      else                  { sph.theta=Math.PI/4; sph.phi=0.72; sph.r=16; }
      sync();
    },
  };
}

// ── React component ─────────────────────────────────────────────
export default function ThreeDViewer({ roomData, constraints, gltfUrl, loading }) {
  const mountRef    = useRef(null);
  const rendererRef = useRef(null);
  const cameraRef   = useRef(null);
  const controlsRef = useRef(null);
  const sceneRef    = useRef(null);
  const rafRef      = useRef(null);
  const containerRef= useRef(null);

  const [wireframe,  setWireframe]  = useState(false);
  const [preset,     setPreset]     = useState('iso');
  const [selectedId, setSelectedId] = useState(null);
  const [fullscreen, setFullscreen] = useState(false);

  const hasRooms  = roomData && roomData.length > 0;
  const selRoom   = roomData?.find(r => r.id === selectedId) ?? null;

  // ── Build / rebuild scene ────────────────────────────────────
  useEffect(() => {
    const el = mountRef.current;
    if (!el) return;

    const W = el.clientWidth  || 720;
    const H = el.clientHeight || 400;

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(W, H);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;
    renderer.outputColorSpace = THREE.SRGBColorSpace;
    el.innerHTML = '';
    el.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    const camera = new THREE.PerspectiveCamera(48, W / H, 0.1, 200);
    cameraRef.current = camera;

    // On-demand rendering: only paint a frame when something actually changes.
    let needsRender = true;
    let isVisible = true;
    const requestRender = () => { needsRender = true; };

    const controls = createControls(camera, renderer.domElement, requestRender);
    controls.setPreset('iso');
    controlsRef.current = controls;

    const { scene, meshes, spinMesh } = buildScene(hasRooms ? roomData : []);
    sceneRef.current = { scene, meshes, requestRender };

    // Lighting
    scene.add(new THREE.AmbientLight(0xfff8f0, 0.7));
    const sun = new THREE.DirectionalLight(0xfff5e8, 1.8);
    sun.position.set(14, 20, 10);
    sun.castShadow = true;
    sun.shadow.mapSize.set(1024, 1024);
    sun.shadow.camera.left = sun.shadow.camera.bottom = -20;
    sun.shadow.camera.right = sun.shadow.camera.top  =  20;
    sun.shadow.camera.far = 60;
    scene.add(sun);
    const warm = new THREE.PointLight(0xffd080, 0.6, 25);
    warm.position.set(-8, 5, -6);
    scene.add(warm);
    const fill = new THREE.PointLight(0xd0e8ff, 0.4, 30);
    fill.position.set(8, 4, 8);
    scene.add(fill);

    // Click to select
    const ray = new THREE.Raycaster();
    const mp  = new THREE.Vector2();
    function onClick(e) {
      const rect = renderer.domElement.getBoundingClientRect();
      mp.x =  ((e.clientX - rect.left)  / rect.width)  * 2 - 1;
      mp.y = -((e.clientY - rect.top)   / rect.height) * 2 + 1;
      ray.setFromCamera(mp, camera);
      const hits = ray.intersectObjects(scene.children, true);
      if (hits.length) {
        const id = hits[0].object.userData.roomId;
        if (id) { setSelectedId(p => p === id ? null : id); return; }
      }
      setSelectedId(null);
    }
    renderer.domElement.addEventListener('click', onClick);

    // Resize — only react when the size truly changed.
    let lastW = W, lastH = H;
    const ro = new ResizeObserver(() => {
      const w = el.clientWidth, h = el.clientHeight;
      if (!w || !h || (w === lastW && h === lastH)) return;
      lastW = w; lastH = h;
      renderer.setSize(w, h);
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      requestRender();
    });
    ro.observe(el);

    // Pause rendering entirely while the viewer is scrolled off-screen.
    const io = new IntersectionObserver(
      ([entry]) => { isVisible = entry.isIntersecting; if (isVisible) requestRender(); },
      { threshold: 0.01 }
    );
    io.observe(el);

    // Render loop — nearly free when idle; only paints when dirty or spinning.
    function animate() {
      rafRef.current = requestAnimationFrame(animate);
      if (!isVisible) return;
      if (spinMesh) {
        spinMesh.rotation.y += 0.012;
        renderer.render(scene, camera);
        return;
      }
      if (needsRender) {
        needsRender = false;
        renderer.render(scene, camera);
      }
    }
    animate();

    return () => {
      cancelAnimationFrame(rafRef.current);
      ro.disconnect();
      io.disconnect();
      renderer.domElement.removeEventListener('click', onClick);
      // Free all GPU resources to prevent memory / WebGL-context leaks
      // (the main cause of Chrome's GPU process crashing after several rebuilds).
      scene.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) {
          const mats = Array.isArray(o.material) ? o.material : [o.material];
          mats.forEach((m) => {
            for (const k in m) {
              const v = m[k];
              if (v && v.isTexture) v.dispose();
            }
            m.dispose();
          });
        }
      });
      renderer.dispose();
      renderer.forceContextLoss();
      if (el) el.innerHTML = '';
      sceneRef.current = null;
    };
  }, [roomData]);

  // ── Wireframe ────────────────────────────────────────────────
  useEffect(() => {
    sceneRef.current?.scene.traverse(o => {
      if (o.isMesh && o.material && !o.userData.isSpin)
        o.material.wireframe = wireframe;
    });
    sceneRef.current?.requestRender?.();
  }, [wireframe]);

  // ── Highlight selection ──────────────────────────────────────
  useEffect(() => {
    sceneRef.current?.scene.traverse(o => {
      if (o.isMesh && o.material && o.userData.roomId) {
        const sel = o.userData.roomId === selectedId;
        o.material.emissive = new THREE.Color(sel ? 0xc8a96e : 0x000000);
        o.material.emissiveIntensity = sel ? 0.4 : 0;
      }
    });
    sceneRef.current?.requestRender?.();
  }, [selectedId]);

  const applyPreset = useCallback((p) => {
    setPreset(p);
    controlsRef.current?.setPreset(p);
  }, []);

  const handleExportGLTF = useCallback(() => {
    const s = sceneRef.current?.scene;
    if (s) exportSceneToGLTF(s, 'archvastu-3d-model.glb').catch(() => {});
  }, []);

  useEffect(() => {
    const h = () => setFullscreen(!!document.fullscreenElement);
    document.addEventListener('fullscreenchange', h);
    return () => document.removeEventListener('fullscreenchange', h);
  }, []);

  const PALETTE = {
    living_room:'#8ec8e8', master_bedroom:'#88c8a0', bedroom:'#88aacc',
    bathroom:'#8eaab8', kitchen:'#e8c070', pooja_room:'#e8d898',
    balcony:'#a8c0b8', dining:'#b8a0d0', entrance:'#e0b888',
  };

  return (
    <div
      ref={containerRef}
      className={`panel three-d-viewer${fullscreen ? ' fullscreen' : ''}`}
      style={{ position: 'relative' }}
    >
      {/* Header */}
      <div className="panel-header viewer-header">
        <div className="viewer-title">
          <h3>3D Model</h3>
          {constraints && (
            <span className="viewer-subtitle">
              {constraints.bhk_label}{constraints.total_area_sqft ? ` · ${constraints.total_area_sqft} sqft` : ''}
            </span>
          )}
        </div>
        <div className="viewer-badge-row">
          {hasRooms && <span className="badge success">Live</span>}
          {hasRooms && (
            <button type="button" className="icon-btn-sm" title="Download 3D model (.glb)"
              onClick={handleExportGLTF}>
              <Download size={15} />
            </button>
          )}
          <button type="button" className="icon-btn-sm" title="Fullscreen"
            onClick={() => fullscreen ? document.exitFullscreen() : containerRef.current?.requestFullscreen()}>
            <Maximize2 size={15} />
          </button>
        </div>
      </div>

      {loading && (
        <div className="loading-overlay">
          <div className="spinner" />
          <p>Building 3D scene…</p>
        </div>
      )}

      {/* Canvas */}
      <div
        ref={mountRef}
        style={{
          width: '100%',
          height: fullscreen ? 'calc(100vh - 170px)' : 400,
          borderRadius: 10,
          overflow: 'hidden',
          background: '#1a1a2e',
          cursor: 'grab',
        }}
      />

      {/* Room info card */}
      {selRoom && (
        <div className="selected-room-info">
          <button type="button" className="close-btn" onClick={() => setSelectedId(null)}>✕</button>
          <strong>{selRoom.name}</strong>
          <div className="info-row"><span>Area</span><span>{selRoom.area_sqft} sqft</span></div>
          <div className="info-row"><span>Zone</span><span>{selRoom.zone}</span></div>
          <div className="info-row"><span>Type</span><span>{selRoom.type.replace(/_/g,' ')}</span></div>
        </div>
      )}

      {/* Toolbar */}
      <div className="viewer-toolbar">
        <div className="toolbar-group">
          {[
            { id:'iso',         icon:<Layers  size={13}/>, label:'Iso'   },
            { id:'top',         icon:<Eye     size={13}/>, label:'Top'   },
            { id:'front',       icon:<Eye     size={13}/>, label:'Front' },
            { id:'perspective', icon:<RotateCcw size={13}/>, label:'Free' },
          ].map(({ id, icon, label }) => (
            <button key={id} type="button"
              className={preset === id ? 'active' : ''}
              onClick={() => applyPreset(id)}>
              {icon} {label}
            </button>
          ))}
        </div>
        <div className="toolbar-group">
          <button type="button" className={wireframe ? 'active' : ''} onClick={() => setWireframe(w => !w)}>
            <Box size={13} /> {wireframe ? 'Solid' : 'Wire'}
          </button>
        </div>
      </div>

      {/* Legend */}
      {hasRooms && (
        <div className="room-legend">
          {roomData.map(r => (
            <button key={r.id} type="button"
              className={`legend-item${selectedId === r.id ? ' active' : ''}`}
              style={{ '--room-color': PALETTE[r.type] ?? '#aaa' }}
              onClick={() => setSelectedId(p => p === r.id ? null : r.id)}>
              <span className="legend-dot" />{r.name}
            </button>
          ))}
        </div>
      )}

      {!hasRooms && (
        <p style={{ textAlign:'center', color:'#a09a92', fontSize:'0.82rem', marginTop:8 }}>
          Generate a floor plan to see the 3D model with furniture
        </p>
      )}
    </div>
  );
}

ThreeDViewer.propTypes = {
  roomData:    PropTypes.array,
  constraints: PropTypes.object,
  gltfUrl:     PropTypes.string,
  loading:     PropTypes.bool,
};
