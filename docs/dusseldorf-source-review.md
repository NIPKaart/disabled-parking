# Düsseldorf municipal parking review

Checked 2026-12-30 for [#818](https://github.com/NIPKaart/disabled-parking/issues/818). Keep `de-duesseldorf` / `behplz-general` local. The [general parking catalog](https://open.nrw/dataset/allgemeine-behindertenparkplatze-in-dusseldorf-d) is published by the city's Amt für Verkehrsmanagement. [AGS 05111000](https://www.statistikportal.de/de/gemeindeverzeichnis/05111000), DE-NW. This selection is separate from the Düsseldorf garage catalog.

## Access and reuse

The [city guidance](https://www.duesseldorf.de/verkehrsmanagement/mobil-in-duesseldorf/mit-dem-auto/standard-titel) distinguishes blue EU permit holders from individually reserved places. The [catalog metadata](https://open.nrw/api/3/action/package_show?id=d12b25bd-1b85-4806-bc78-40bb3fee65e9) explicitly selects general spaces, describes the fields and links the map layer `behplz`. The [city map configuration](https://maps.duesseldorf.de/viewer/config/layer-wms.json) maps that exact key to `verkehr:behindertenparkplatz`. All 340 features had that key and city. A different layer, municipality or personal/private reservation signal blocks the whole export for review. Signage and time limits still apply.

The catalog lists [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0) for its distributions. The [listed GeoJSON](https://opendata.duesseldorf.de/sites/default/files/Behindertenparkpl%C3%A4tze_1.geojson), JSON and KML resources timed out from the test environment. This does not establish a general outage. The WFS is reachable, but its [linked metadata](https://apps.geoportal.nrw.de/soapServices/CSWStartup?REQUEST=GetRecordById&SERVICE=CSW&VERSION=2.0.2&OUTPUTSCHEMA=http://www.isotc211.org/2005/gmd&ID=d42b8337-5b0d-46ba-b4e7-04c3b87d9ba3&elementSetName=full) describes internal municipal use. The capabilities report no access constraints. Neither a public endpoint nor a matching map proves permission to redistribute that WFS.

Leave `licence` null and keep this selection out of the scheduler and private R2. Before activation, obtain confirmation from the city's Open Data team or verify a directly licensed distribution against the selection, IDs, counts and dates. Never switch feeds silently. A daily interval is a proposed check interval only. The catalog describes a quarterly cadence.

## Observed selection

- The [WFS count](https://maps.duesseldorf.de/services/verkehr/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=verkehr:behindertenparkplatz&resultType=hits) and [full GeoJSON](https://maps.duesseldorf.de/services/verkehr/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=verkehr:behindertenparkplatz&outputFormat=application/json&srsName=EPSG:4326) both gave 340. The client checks matched, returned, total and unique feature counts and rejects continuation. Two independent exports had identical records. This does not prove continuity over a future revision or all-city coverage.
- 340 original WFS IDs, each checked against `_uuid`. Only 337 distinct points. Retain all IDs even at shared coordinates. The two Heyestraße 77 records differ in time restrictions. Use the catalog review window 6.60–7.00 E, 51.10–51.40 N. The service advertises a tighter extent that misses some returned records.
- 339 records reported 522 bays combined. Stephanstraße 1 had no count. Zero stays zero. Never expand one point into multiple markers. Preserve all original properties including 147 time restrictions. Record updates range from 2022-10-28 to 2026-10-05. They are neither field inspections nor the WFS request time.
- The [NRW bundle](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/behindertenparkplaetze-nrw.json) contained no point in the review window among 667 records. A Köln street name includes Düsseldorfer. Do not select by substring.

## Reproduce

Run `uv sync --locked` and `uv run python export.py --city dusseldorf --output /tmp/dusseldorf.json`. Replace the temporary [client pin](https://github.com/klaasnicolaas/python-dusseldorf/pull/1324) with a tested PyPI release before merging the collector. No municipal data fixture is committed.

In a dedicated core test checkout with PostgreSQL/PostGIS, set `DUESSELDORF_ACCEPTANCE_FILE=/tmp/dusseldorf.json` for `vendor/bin/pest tests/Feature/SourceDiscoveryTest.php --filter='German municipal'`. Isolated discovery, manual approval, initial publication and repeat intake passed against simulated S3 responses. The collector retry test uses a mock bucket and temporary test registration. Neither is evidence of real R2 delivery or production publication.
