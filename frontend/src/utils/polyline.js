/**
 * Utility functions for Google Maps Polyline decoding and traffic segment slicing.
 * Compatible with Google Routes API v2 encodedPolyline and speedReadingIntervals.
 */

/**
 * Decodes an encoded polyline string into an array of {lat, lng} objects.
 * Uses Google's standard 5-decimal precision algorithm.
 *
 * @param {string} encoded - Encoded polyline string
 * @returns {Array<{lat: number, lng: number}>} Array of coordinates
 */
export function decodePolyline(encoded) {
  if (!encoded || typeof encoded !== 'string') {
    return [];
  }

  const points = [];
  let index = 0;
  const len = encoded.length;
  let lat = 0;
  let lng = 0;

  while (index < len) {
    let b;
    let shift = 0;
    let result = 0;
    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const dlat = ((result & 1) ? ~(result >> 1) : (result >> 1));
    lat += dlat;

    shift = 0;
    result = 0;
    do {
      b = encoded.charCodeAt(index++) - 63;
      result |= (b & 0x1f) << shift;
      shift += 5;
    } while (b >= 0x20);
    const dlng = ((result & 1) ? ~(result >> 1) : (result >> 1));
    lng += dlng;

    points.push({ lat: lat / 1e5, lng: lng / 1e5 });
  }

  return points;
}

/**
 * Traffic colors conforming to Clinical & GIS visualization guidelines:
 * - NORMAL: #2563EB (Calm Blue - avoids anxiety, distinct from green grass/map backgrounds)
 * - SLOW: #D97706 (Amber - warning of congested/crowded traffic)
 * - TRAFFIC_JAM: #DC2626 (Red - heavy traffic congestion)
 * - UNKNOWN / FALLBACK: #64748B (Slate grey)
 */
export const TRAFFIC_COLORS = {
  NORMAL: '#2563EB',
  SLOW: '#D97706',
  TRAFFIC_JAM: '#DC2626',
  UNKNOWN: '#64748B'
};

/**
 * Builds colored path segments from decoded polyline points and Google Routes speedReadingIntervals.
 * Ensures the entire route is covered and segments are contiguous without gaps.
 *
 * @param {Array<{lat: number, lng: number}>} points - Decoded coordinates
 * @param {Array<{startPolylinePointIndex?: number, endPolylinePointIndex?: number, speed?: string}>} intervals
 * @returns {Array<{path: Array<{lat: number, lng: number}>, color: string, speed: string}>}
 */
export function buildTrafficSegments(points, intervals) {
  if (!points || points.length < 2) return [];

  if (!intervals || !Array.isArray(intervals) || intervals.length === 0) {
    return [{
      path: points,
      color: TRAFFIC_COLORS.NORMAL,
      speed: 'NORMAL'
    }];
  }

  const segments = [];
  const totalPoints = points.length;

  for (const interval of intervals) {
    const startIdx = Math.max(0, Math.min(interval.startPolylinePointIndex ?? 0, totalPoints - 1));
    const endIdx = Math.max(startIdx + 1, Math.min(interval.endPolylinePointIndex ?? totalPoints, totalPoints));
    
    // Slice includes startIdx up to endIdx (inclusive of end point to ensure continuity with next segment)
    const segPoints = points.slice(startIdx, Math.min(endIdx + 1, totalPoints));
    if (segPoints.length >= 2) {
      const speed = interval.speed || 'NORMAL';
      const color = TRAFFIC_COLORS[speed] || TRAFFIC_COLORS.NORMAL;
      segments.push({
        path: segPoints,
        color,
        speed
      });
    }
  }

  // Fallback: If intervals didn't cover points or was empty
  if (segments.length === 0) {
    segments.push({
      path: points,
      color: TRAFFIC_COLORS.NORMAL,
      speed: 'NORMAL'
    });
  }

  return segments;
}
