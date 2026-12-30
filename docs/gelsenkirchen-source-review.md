# Gelsenkirchen source review

Checked 2026-12-30 for [#856](https://github.com/NIPKaart/disabled-parking/issues/856). The registered selection `de-gelsenkirchen-public` / `reviewed-public` covers the [city collection][city] in DE-NW, AGS 05513000, excluding ID 126696.

| Topic | Conclusion | Mapping and evidence |
| --- | --- | --- |
| Reuse | Geodatenmanagement der Stadt Gelsenkirchen publishes the [JSON resource][metadata] under [DL-DE-ZERO 2.0][terms]. | The resource's `license` carries the terms even though the dataset-level licence field is empty. Retain the publisher and original properties. |
| Scope | The city describes public disabled parking. The [filtered response][full] contained 218 of 219 points. | Request `filter=ID <> 126696` with `filter-lang=cql2-text` on every page. Keep distinct points at the same address. |
| Access | Public use of the forecourt at Oberfeldinger Straße 26 ([126696][point]) remains unconfirmed. | Fail the whole delivery if that ID returns, a name contains “privat” or `Zugang` is populated. Verify permission and signage before reconsidering the exclusion. |
| Identity | Full responses at 14:19 and 16:09 UTC matched on all 219 features. The standalone NRW feed contained the same numeric suffixes. This does not guarantee stability after a future database rebuild. | Retain the entire `behindertenparkplatz.<ID>` as external ID, numeric `properties.ID`, original Point and `Strasse` including house number. Recheck ID continuity after the next source revision. Never merge by address or substitute an NRW ID. |
| Currency | Neither the API response time nor a publication date dates a field observation. Both capacity fields were empty. | Leave number, orientation and source update date null. A point may represent more than one bay. |
| Completeness | Pages at startIndex 0, 100 and 200 returned 100, 100 and 18 features. They matched the [single response][full]. | Require consistent totals, exact page lengths, unique matching IDs, EPSG:4326 points and reviewed bounds. An invalid page fails the export before file replacement. No fallback or automatic removal. |

## Local handoff

```bash
uv sync --locked
uv run python -m unittest tests.test_gelsenkirchen
uv run python export.py --city gelsenkirchen --output /tmp/gelsenkirchen.json
```

The [fixture](../tests/fixtures/gelsenkirchen.json) retains three original filtered features with reduced counts for offline pagination tests. Use the complete export for isolated core acceptance. Source approval and publication remain with core.

[city]: https://gelsenkirchen.opendata.ruhr/dataset/behindertenparkplatze-der-stadt-gelsenkirchen
[metadata]: https://gelsenkirchen.opendata.ruhr/api/3/action/package_show?id=behindertenparkplatze-der-stadt-gelsenkirchen
[terms]: https://www.govdata.de/dl-de/zero-2-0
[full]: https://maps.gelsenkirchen.de/geoserver/infrastrukturdatenbank/ogc/features/v1/collections/behindertenparkplatz/items?f=json&limit=1000&filter=ID%20%3C%3E%20126696&filter-lang=cql2-text
[point]: https://maps.gelsenkirchen.de/geoserver/infrastrukturdatenbank/ogc/features/v1/collections/behindertenparkplatz/items/behindertenparkplatz.126696?f=json
