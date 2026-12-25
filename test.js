'use strict';

const assert = require('assert');
const z = require('./index.js');

let n = 0;
function check(name, fn) { fn(); n++; console.log('ok ' + name); }

check('a Manhattan ZCTA resolves to New York County, NY', function () {
  const r = z.lookup('10001');
  assert.strictEqual(r.state, 'NY');
  assert.strictEqual(r.county, 'New York County');
  assert.strictEqual(r.countyGeoid, '36061');
  assert.strictEqual(r.place, 'New York city');
  assert.ok(r.lat > 40 && r.lat < 41, 'latitude in range, got ' + r.lat);
  assert.ok(r.lon < -73 && r.lon > -75, 'longitude in range, got ' + r.lon);
});

check('a numeric code and a short code are padded to five digits', function () {
  assert.strictEqual(z.lookup(601).zcta, '00601');
  assert.strictEqual(z.lookup('601').zcta, '00601');
});

check('a code with no ZCTA returns null rather than a guess', function () {
  assert.strictEqual(z.lookup('00000'), null);
  assert.strictEqual(z.lookup('abcde'), null);
  assert.strictEqual(z.exists('10001'), true);
  assert.strictEqual(z.exists('00000'), false);
});

check('shares of a ZCTA in each county sum to about one', function () {
  let multi = 0;
  for (const code of z.all()) {
    const r = z.lookup(code);
    if (r.counties.length > 1) {
      multi++;
      const total = r.counties.reduce(function (s, c) { return s + c.share; }, 0);
      assert.ok(total > 0.9 && total < 1.1, code + ' county shares sum to ' + total);
      if (multi > 400) break;
    }
  }
  assert.ok(multi > 100, 'found ' + multi + ' multi-county ZCTAs');
});

check('counties are ordered by share, largest first', function () {
  for (const code of z.all().slice(0, 3000)) {
    const cs = z.lookup(code).counties;
    for (let i = 1; i < cs.length; i++) {
      assert.ok(cs[i - 1].share >= cs[i].share, code + ' out of order');
    }
  }
});

check('every county and place named in a record has a name', function () {
  for (const code of z.all()) {
    const r = z.lookup(code);
    r.counties.forEach(function (c) { assert.ok(c.name, code + ' county ' + c.geoid + ' unnamed'); });
    r.places.forEach(function (p) { assert.ok(p.name, code + ' place ' + p.geoid + ' unnamed'); });
  }
});

check('every ZCTA names at least one state and one county', function () {
  for (const code of z.all()) {
    const r = z.lookup(code);
    assert.ok(r.states.length >= 1, code + ' has no state');
    assert.ok(r.counties.length >= 1, code + ' has no county');
  }
});

check('byState returns only ZCTAs in that state', function () {
  const ri = z.byState('RI');
  assert.ok(ri.length > 50 && ri.length < 200, 'Rhode Island ZCTAs: ' + ri.length);
  ri.forEach(function (code) {
    assert.ok(z.lookup(code).states.indexOf('RI') !== -1, code);
  });
});

check('byCounty returns only ZCTAs in that county', function () {
  const kings = z.byCounty('36047');
  assert.ok(kings.length > 20, 'Kings County ZCTAs: ' + kings.length);
  kings.forEach(function (code) {
    const ids = z.lookup(code).counties.map(function (c) { return c.geoid; });
    assert.ok(ids.indexOf('36047') !== -1, code);
  });
});

check('a Connecticut ZCTA keeps its 2020 county and says it is retired', function () {
  const r = z.lookup('06103');
  assert.strictEqual(r.state, 'CT');
  assert.strictEqual(r.county, 'Hartford County');
  assert.strictEqual(r.counties[0].retired, true);
});

check('a dissolved village is named and marked retired', function () {
  const hit = z.lookup('10960').places.filter(function (p) { return p.geoid === '3669441'; });
  assert.strictEqual(hit.length, 1);
  assert.strictEqual(hit[0].name, 'South Nyack village');
  assert.strictEqual(hit[0].retired, true);
});

check('a reclassified place carries its 2025 name', function () {
  const hits = z.findCounty('Autauga');
  assert.ok(hits.length >= 1);
  let found = null;
  for (const code of z.all()) {
    const p = z.lookup(code).places.filter(function (q) { return q.geoid === '5024400'; });
    if (p.length) { found = p[0]; break; }
  }
  assert.ok(found, 'Essex Junction not found in any ZCTA');
  assert.strictEqual(found.name, 'Essex Junction village');
  assert.strictEqual(found.nameNow, 'Essex Junction city');
  assert.strictEqual(found.retired, false);
});

check('findCounty matches on name', function () {
  const hits = z.findCounty('Autauga');
  assert.strictEqual(hits.length, 1);
  assert.strictEqual(hits[0].geoid, '01001');
  assert.strictEqual(hits[0].state, 'AL');
});

check('near returns the ZCTA containing the point first', function () {
  const r = z.lookup('10001');
  const hits = z.near(r.lat, r.lon, 2);
  assert.strictEqual(hits[0].zcta, '10001');
  assert.strictEqual(hits[0].miles, 0);
  for (let i = 1; i < hits.length; i++) {
    assert.ok(hits[i - 1].miles <= hits[i].miles, 'not sorted');
  }
});

check('distance between two known ZCTAs is plausible', function () {
  const d = z.distance('10001', '90210');
  assert.ok(d > 2300 && d < 2500, 'New York to Beverly Hills: ' + d + ' miles');
  assert.strictEqual(z.distance('10001', '00000'), null);
});

check('ZCTA count and source list are present', function () {
  assert.ok(z.all().length > 33000, 'ZCTAs: ' + z.all().length);
  assert.ok(z.sources().sources.length >= 4);
  z.sources().sources.forEach(function (s) {
    assert.ok(/^https:\/\/www2\.census\.gov\//.test(s.url), s.url);
  });
  assert.ok(/not the ZIP code itself/.test(z.sources().caveat));
});

console.log('\n' + n + ' checks passed, ' + z.all().length + ' ZCTAs');
