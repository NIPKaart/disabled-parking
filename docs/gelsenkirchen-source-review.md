# Gelsenkirchen source review

Checked 2026-12-29 for [#856](https://github.com/NIPKaart/disabled-parking/issues/856). The selection `de-gelsenkirchen` / `behindertenparkplatz-all` covers the [city collection][city] in DE-NW, AGS 05513000. It is available for local review only.

| Topic | Conclusion | Mapping and evidence |
| --- | --- | --- |
| Reuse | Geodatenmanagement der Stadt Gelsenkirchen publishes the [JSON resource][metadata] under [DL-DE-ZERO 2.0][terms]. | The resource's `license` carries the terms even though the dataset-level licence field is empty. Retain the publisher and original properties. |
| Scope | The city describes public disabled parking. One name needs clarification. | The sample contained 218 general points and one unknown. Keep all 219 distinct points, including multiple points at the same address. No claim of citywide coverage. |
| Access | [126696][point] at Oberfeldinger Straße 26 mentions a private area opposite or at the market. Neither the empty `Zugang` field nor the [NRW copy][nrw] establishes which area is private. | Keep `access_category=unknown` even if the name changes. Ask the city which area the qualification covers and verify parking signs before offering this location as public. Unknown access alone does not prevent display in core. |
| Identity | Full responses at 14:19 and 16:09 UTC matched on all 219 features. The standalone NRW feed contained the same numeric suffixes. This does not guarantee stability after a future database rebuild. | Retain the entire `behindertenparkplatz.<ID>` as external ID, numeric `properties.ID`, original Point and `Strasse` including house number. Recheck ID continuity after the next source revision. Never merge by address or substitute an NRW ID. |
| Currency | Neither the API response time nor a publication date dates a field observation. Both capacity fields were empty. | Leave number, orientation and source update date null. A point may represent more than one bay. |
| Completeness | Pages at startIndex 0, 100 and 200 returned 100, 100 and 19 features. They matched the [single response][full]. | Require consistent totals, exact page lengths, unique matching IDs, EPSG:4326 points and reviewed bounds. An invalid page fails the export before file replacement. No fallback or automatic removal. |

## Local handoff

```bash
uv sync --locked
uv run python -m unittest tests.test_gelsenkirchen
uv run python export.py --city gelsenkirchen --output /tmp/gelsenkirchen.json
```

The [fixture](../tests/fixtures/gelsenkirchen.json) retains three original features with reduced counts for offline pagination tests. Use the complete live export for [core #1578](https://github.com/NIPKaart/core/issues/1578). A local run against [core aaeaf7d](https://github.com/NIPKaart/core/commit/aaeaf7d1ccb24398e16908491222e3b0c2679ad2) used the German municipal discovery test with the exported file, geographic sync, mocked bucket and isolated PostgreSQL/PostGIS. All 219 records retained their UUIDs on repeat import, with unknown capacities and no community or offstreet records. No operational approval or scheduled delivery was performed.

[city]: https://gelsenkirchen.opendata.ruhr/dataset/behindertenparkplatze-der-stadt-gelsenkirchen
[metadata]: https://gelsenkirchen.opendata.ruhr/api/3/action/package_show?id=behindertenparkplatze-der-stadt-gelsenkirchen
[terms]: https://www.govdata.de/dl-de/zero-2-0
[full]: https://maps.gelsenkirchen.de/geoserver/infrastrukturdatenbank/ogc/features/v1/collections/behindertenparkplatz/items?f=json&limit=1000
[point]: https://maps.gelsenkirchen.de/geoserver/infrastrukturdatenbank/ogc/features/v1/collections/behindertenparkplatz/items/behindertenparkplatz.126696?f=json
[nrw]: https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/behindertenparkplaetze-gelsenkirchen.json
