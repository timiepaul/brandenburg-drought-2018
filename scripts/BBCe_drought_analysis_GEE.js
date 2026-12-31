// Did vegetation in more varied landscapes hold up better in the 2018 drought?
// Study area: Brandenburg. Run in the Earth Engine Code Editor.

// ---------- 1. Settings ----------
var states = ee.FeatureCollection('FAO/GAUL/2015/level1');
var region = states.filter(ee.Filter.eq('ADM1_NAME', 'Brandenburg')).geometry();
var startMonth = 7, endMonth = 8;        // July and August
var baseYears = ee.List.sequence(2001, 2017);
Map.centerObject(region, 8);

// ---------- 2. Vegetation greenness (MODIS NDVI, 250 m, every 16 days) ----------
// SummaryQA: 0 = good, 1 = marginal. We drop snow (2) and cloud (3).
var modis = ee.ImageCollection('MODIS/061/MOD13Q1').map(function(img) {
  return img.select('NDVI').multiply(0.0001)
    .updateMask(img.select('SummaryQA').lte(1))
    .copyProperties(img, ['system:time_start']);
});
function summerNdvi(year) {
  return modis
    .filter(ee.Filter.calendarRange(year, year, 'year'))
    .filter(ee.Filter.calendarRange(startMonth, endMonth, 'month'))
    .mean().rename('NDVI');
}

// ---------- 3. How unusual was 2018? ----------
// z = (this year - normal) / usual year-to-year variation
var baseline = ee.ImageCollection.fromImages(baseYears.map(summerNdvi));
var normal = baseline.mean();
var spread = baseline.reduce(ee.Reducer.stdDev());
function zScore(year) { return summerNdvi(year).subtract(normal).divide(spread); }
var z2018 = zScore(2018).rename('z2018');
var z2019 = zScore(2019).rename('z2019');
Map.addLayer(z2018.clip(region),
  {min: -3, max: 3, palette: ['8c510a', 'f5f5f5', '01665e']}, 'NDVI z-score 2018');

// Simple event detection: a pixel is "hit" when z is below -1.5
var hit = z2018.lt(-1.5).rename('hit');
Map.addLayer(hit.selfMask().clip(region), {palette: ['d7191c']}, 'Hit in 2018', false);

// ---------- 4. Land cover before the drought (CORINE 2012, 100 m) ----------
var corine = ee.Image('COPERNICUS/CORINE/V20/100m/2012').select('landcover');
var forest = corine.gte(311).and(corine.lte(313));
var grass = corine.eq(231);
// Crops are left out on purpose: harvest looks like drought damage from space.

// ---------- 5. Rain, April to August 2018, as a share of normal ----------
var rain = ee.ImageCollection('IDAHO_EPSCOR/TERRACLIMATE').select('pr')
  .filter(ee.Filter.calendarRange(4, 8, 'month'));
var rain2018 = rain.filter(ee.Filter.calendarRange(2018, 2018, 'year')).sum();
var rainNormal = rain.filter(ee.Filter.calendarRange(2001, 2017, 'year')).sum().divide(17);
var rainShare = rain2018.divide(rainNormal).rename('rain_share');

// ---------- 6. 10 km grid and landscape diversity ----------
var grid = region.coveringGrid('EPSG:3035', 10000);
// Second CORINE level: 311 becomes 31, 211 becomes 21, and so on
var classes = corine.divide(10).floor().toInt().rename('cls');
var withClasses = classes.reduceRegions({
  collection: grid, reducer: ee.Reducer.frequencyHistogram(), scale: 100, crs: 'EPSG:3035'
}).filter(ee.Filter.notNull(['histogram']));
var withDiversity = withClasses.map(function(cell) {
  var counts = ee.Array(ee.Dictionary(cell.get('histogram')).values());
  var share = counts.divide(counts.reduce(ee.Reducer.sum(), [0]).get([0]));
  var shannon = share.multiply(share.log()).reduce(ee.Reducer.sum(), [0]).get([0]).multiply(-1);
  return cell.set('shannon', shannon);
});

// ---------- 7. Average per grid cell ----------
var response = ee.Image.cat([
  z2018.updateMask(forest).rename('forest_z2018'),
  z2019.updateMask(forest).rename('forest_z2019'),
  hit.updateMask(forest).rename('forest_hit'),
  z2018.updateMask(grass).rename('grass_z2018'),
  z2019.updateMask(grass).rename('grass_z2019'),
  hit.updateMask(grass).rename('grass_hit'),
  rainShare
]);
var table = response.reduceRegions({
  collection: withDiversity,
  reducer: ee.Reducer.mean().combine({reducer2: ee.Reducer.count(), sharedInputs: true}),
  scale: 250, crs: 'EPSG:3035', tileScale: 4
});
print('First cell (check the values)', table.first());
print('Number of cells', table.size());

// ---------- 8. Export: press RUN in the Tasks tab ----------
Export.table.toDrive({
  collection: table, description: 'bbce_brandenburg_2018', fileFormat: 'CSV',
  selectors: ['shannon', 'rain_share_mean',
    'forest_z2018_mean', 'forest_z2018_count', 'forest_z2019_mean', 'forest_hit_mean',
    'grass_z2018_mean', 'grass_z2018_count', 'grass_z2019_mean', 'grass_hit_mean']
});
Export.image.toDrive({
  image: z2018.clip(region).toFloat(), description: 'z2018_map', region: region,
  scale: 250, crs: 'EPSG:3035', maxPixels: 1e9
});
