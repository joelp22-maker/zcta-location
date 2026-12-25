'use strict';

const data = require('./data.json');

function pad(zcta) {
  const s = String(zcta == null ? '' : zcta).trim();
  if (!/^[0-9]{1,5}$/.test(s)) return null;
  return s.padStart(5, '0');
}

function named(tab, geoid, share) {
  const c = tab[geoid] || {};
  return {
    geoid: geoid,
    name: c.name || null,
    state: c.state || null,
    share: share,
    // What the 2025 Gazetteer calls it, when that differs, and whether the
    // 2025 Gazetteer no longer lists it at all.
    nameNow: c.now || c.name || null,
    retired: !!c.gone2025
  };
}

function county(geoid, share) { return named(data.counties, geoid, share); }

function place(geoid, share) { return named(data.places, geoid, share); }

function record(code, rec) {
  const counties = rec.co.map(function (r) { return county(r[0], r[1]); });
  const places = rec.pl.map(function (r) { return place(r[0], r[1]); });
  return {
    zcta: code,
    states: rec.st,
    state: rec.st[0] || null,
    counties: counties,
    county: counties.length ? counties[0].name : null,
    countyGeoid: counties.length ? counties[0].geoid : null,
    places: places,
    place: places.length ? places[0].name : null,
    placeGeoid: places.length ? places[0].geoid : null,
    lat: rec.lat,
    lon: rec.lon,
    landSqMi: rec.sqmi
  };
}

/** The record for one ZCTA, or null if the Census Bureau defines no such ZCTA. */
function lookup(zcta) {
  const code = pad(zcta);
  if (!code) return null;
  const rec = data.zctas[code];
  return rec ? record(code, rec) : null;
}

/** True if the Census Bureau defines a ZCTA with this five-digit code. */
function exists(zcta) {
  const code = pad(zcta);
  return !!(code && data.zctas[code]);
}

/** Every ZCTA with any land in the given state, as two-letter USPS code. */
function byState(usps) {
  const st = String(usps || '').trim().toUpperCase();
  const out = [];
  for (const code in data.zctas) {
    if (data.zctas[code].st.indexOf(st) !== -1) out.push(code);
  }
  return out;
}

/** Every ZCTA with any land in the given county, by five-digit county GEOID. */
function byCounty(geoid) {
  const g = String(geoid || '').trim().padStart(5, '0');
  const out = [];
  for (const code in data.zctas) {
    const co = data.zctas[code].co;
    for (let i = 0; i < co.length; i++) {
      if (co[i][0] === g) { out.push(code); break; }
    }
  }
  return out;
}

/** County GEOIDs and names matching a name, case-insensitive substring. */
function findCounty(name) {
  const q = String(name || '').trim().toLowerCase();
  const out = [];
  for (const geoid in data.counties) {
    const c = data.counties[geoid];
    if (c.name.toLowerCase().indexOf(q) !== -1) {
      out.push({ geoid: geoid, name: c.name, state: c.state });
    }
  }
  return out;
}

function miles(aLat, aLon, bLat, bLon) {
  const R = 3958.7613;
  const toRad = Math.PI / 180;
  const dLat = (bLat - aLat) * toRad;
  const dLon = (bLon - aLon) * toRad;
  const h = Math.sin(dLat / 2) * Math.sin(dLat / 2) +
    Math.cos(aLat * toRad) * Math.cos(bLat * toRad) *
    Math.sin(dLon / 2) * Math.sin(dLon / 2);
  return 2 * R * Math.asin(Math.min(1, Math.sqrt(h)));
}

/**
 * ZCTAs whose internal point is within `radiusMiles` of a latitude and
 * longitude, nearest first. Each entry carries `miles`.
 */
function near(lat, lon, radiusMiles) {
  const la = Number(lat), lo = Number(lon), r = Number(radiusMiles);
  if (!isFinite(la) || !isFinite(lo) || !isFinite(r)) return [];
  const out = [];
  for (const code in data.zctas) {
    const rec = data.zctas[code];
    const d = miles(la, lo, rec.lat, rec.lon);
    if (d <= r) out.push({ zcta: code, miles: Math.round(d * 100) / 100, state: rec.st[0] || null });
  }
  out.sort(function (a, b) { return a.miles - b.miles; });
  return out;
}

/** Distance in miles between the internal points of two ZCTAs, or null. */
function distance(a, b) {
  const x = lookup(a), y = lookup(b);
  if (!x || !y) return null;
  return Math.round(miles(x.lat, x.lon, y.lat, y.lon) * 100) / 100;
}

/** Every ZCTA code the Census Bureau defines. */
function all() {
  return Object.keys(data.zctas);
}

/** Where every value here came from, and the vintage of the boundaries. */
function sources() {
  return data.meta;
}

module.exports = {
  lookup: lookup,
  exists: exists,
  byState: byState,
  byCounty: byCounty,
  findCounty: findCounty,
  near: near,
  distance: distance,
  all: all,
  sources: sources,
  meta: data.meta
};
