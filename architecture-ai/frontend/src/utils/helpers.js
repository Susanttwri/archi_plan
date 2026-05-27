// frontend/src/utils/helpers.js
// Purpose: Formatting helpers for INR, BHK labels, room colors

/** Format number in Indian numbering system */
export function formatINR(amount) {
  const n = Math.round(amount);
  const s = String(Math.abs(n));
  if (s.length <= 3) return `₹${n}`;
  const last3 = s.slice(-3);
  let rest = s.slice(0, -3);
  const parts = [];
  while (rest.length > 2) {
    parts.unshift(rest.slice(-2));
    rest = rest.slice(0, -2);
  }
  if (rest) parts.unshift(rest);
  const formatted = `${parts.join(',')},${last3}`;
  return n < 0 ? `-₹${formatted}` : `₹${formatted}`;
}

/** BHK display label */
export function bhkLabel(bedrooms) {
  return `${bedrooms}BHK`;
}

/** Room type color mapping */
export const ROOM_COLORS = {
  living_room: '#AED6F1',
  master_bedroom: '#A9DFBF',
  bedroom: '#A9CCE3',
  bathroom: '#AEB6BF',
  kitchen: '#FAD7A0',
  pooja_room: '#FDEBD0',
  balcony: '#D5DBDB',
  dining: '#D7BDE2',
};

/** Demo mock responses for offline mode */
export const DEMO_RESPONSES = {
  case1: {
    text: '3BHK house 1200 sqft south-facing with 2 bathrooms, pooja room, balcony',
    constraints: {
      bedrooms: 3, bathrooms: 2, total_area_sqft: 1200, orientation: 'south',
      pooja_room: true, balcony: true, bhk_label: '3BHK',
    },
    vastu_score: 82,
    cost: 3245000,
  },
  case2: {
    text: '2BHK flat 800 sqft north-facing open kitchen',
    constraints: {
      bedrooms: 2, bathrooms: 1, total_area_sqft: 800, orientation: 'north',
      kitchen_type: 'open', bhk_label: '2BHK',
    },
    vastu_score: 78,
    cost: 1980000,
  },
};

export function formatTimestamp(date = new Date()) {
  return date.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit' });
}
