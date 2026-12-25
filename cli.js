#!/usr/bin/env node
'use strict';

const z = require('./index.js');

const args = process.argv.slice(2);
const cmd = args[0];

function out(v) { console.log(JSON.stringify(v, null, 2)); }

if (!cmd || cmd === '--help' || cmd === '-h') {
  console.log('zcta-location <zcta>                  the record for one ZCTA');
  console.log('zcta-location state <XX>              every ZCTA with land in a state');
  console.log('zcta-location county <name>           county GEOIDs matching a name');
  console.log('zcta-location in-county <geoid>       every ZCTA with land in a county');
  console.log('zcta-location near <lat> <lon> <mi>   ZCTAs within a radius, nearest first');
  console.log('zcta-location distance <a> <b>        miles between two ZCTAs');
  console.log('zcta-location sources                 where the values came from');
  process.exit(0);
}

if (cmd === 'state') out(z.byState(args[1]));
else if (cmd === 'county') out(z.findCounty(args[1]));
else if (cmd === 'in-county') out(z.byCounty(args[1]));
else if (cmd === 'near') out(z.near(args[1], args[2], args[3]));
else if (cmd === 'distance') out(z.distance(args[1], args[2]));
else if (cmd === 'sources') out(z.sources());
else {
  const rec = z.lookup(cmd);
  if (!rec) {
    console.error('no ZCTA ' + cmd + ' (ZIP codes serving only PO boxes have no ZCTA)');
    process.exit(1);
  }
  out(rec);
}
