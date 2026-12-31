# Düsseldorf municipal parking review

Checked 2026-12-30 for [#818](https://github.com/NIPKaart/disabled-parking/issues/818). The registered selection is `de-duesseldorf` / `behplz-general`. The [general parking catalog](https://open.nrw/dataset/allgemeine-behindertenparkplatze-in-dusseldorf-d) is published by the city's Amt für Verkehrsmanagement. [AGS 05111000](https://www.statistikportal.de/de/gemeindeverzeichnis/05111000), DE-NW. This selection is separate from the Düsseldorf garage catalog.

## Access and reuse

The [city guidance](https://www.duesseldorf.de/verkehrsmanagement/mobil-in-duesseldorf/mit-dem-auto/standard-titel) distinguishes blue EU permit holders from individually reserved places. The [catalog metadata](https://open.nrw/api/3/action/package_show?id=d12b25bd-1b85-4806-bc78-40bb3fee65e9) explicitly selects general spaces, describes the fields and links the map layer `behplz`. The [city map configuration](https://maps.duesseldorf.de/viewer/config/layer-wms.json) maps that exact key to `verkehr:behindertenparkplatz`. All 340 features had that key and city. A different layer, municipality or personal/private reservation signal blocks the whole export for review. Signage and time limits still apply.

The city links its [JSON](https://opendata.duesseldorf.de/dataset/30461a52-22ed-4f8f-a75b-d22ea8ce8b45/resource/a3b426f0-9bd8-4d07-960f-ad962933aa16) and [KML](https://opendata.duesseldorf.de/dataset/30461a52-22ed-4f8f-a75b-d22ea8ce8b45/resource/b22c8982-bd07-4d71-b2f4-8b501ce0fcd0) distributions directly to the same WFS layer under [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0). Both matched all 340 feature IDs. The JSON distribution in EPSG:25832 matched every source property and differed by less than 5 mm after transformation to WGS84. Use the existing WGS84 request.

The municipal dataset is rejected under [#818](https://github.com/NIPKaart/disabled-parking/issues/818). Kaiserswerther Straße 8 and 281 share the coordinates of number 281. The other shared points also need clarification before reconsideration.

## Observed selection

- The [WFS count](https://maps.duesseldorf.de/services/verkehr/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=verkehr:behindertenparkplatz&resultType=hits) and [full GeoJSON](https://maps.duesseldorf.de/services/verkehr/wfs?service=WFS&version=2.0.0&request=GetFeature&typeNames=verkehr:behindertenparkplatz&outputFormat=application/json&srsName=EPSG:4326) both gave 340. The client checks matched, returned, total and unique feature counts and rejects continuation. Two independent exports had identical records. This does not prove continuity over a future revision or all-city coverage.
- 340 original WFS IDs, each checked against `_uuid`. Only 337 distinct points. Retain all IDs even at shared coordinates. The two Heyestraße 77 records differ in time restrictions. Use the catalog review window 6.60–7.00 E, 51.10–51.40 N. The service advertises a tighter extent that misses some returned records.
- 339 records reported 522 bays combined. Stephanstraße 1 had no count. Zero stays zero. Never expand one point into multiple markers. Preserve all original properties including 147 time restrictions. Record updates range from 2022-10-28 to 2026-10-05. They are neither field inspections nor the WFS request time.
- The [NRW bundle](https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/behindertenparkplaetze-nrw.json) contained no point in the review window among 667 records. A Köln street name includes Düsseldorfer. Do not select by substring.

## Historical checks before rejection

The export CLI now excludes this dataset. The locked [dusseldorf 2.1.0](https://pypi.org/project/dusseldorf/2.1.0/) client verifies the collection before export. No municipal data fixture is committed.

In a dedicated core test checkout with PostgreSQL/PostGIS, set `DUESSELDORF_ACCEPTANCE_FILE=/tmp/dusseldorf.json` for `vendor/bin/pest tests/Feature/SourceDiscoveryTest.php --filter='German municipal'`. Isolated discovery, manual approval, initial publication and repeat intake passed against simulated S3 responses. The collector retry test uses a mock bucket. Neither is evidence of real R2 delivery or production publication.
