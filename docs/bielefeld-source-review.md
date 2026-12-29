# Bielefeld source review

Checked 2026-12-29 for [#857](https://github.com/NIPKaart/disabled-parking/issues/857). The local selection `de-bielefeld` / `parken-schwerbehinderte-p-all` covers the municipal [public disabled parking layer][city] in DE-NW, [AGS 05711000][ags].

| Topic | Conclusion | Mapping and evidence |
| --- | --- | --- |
| Reuse | Stadt Bielefeld - Amt für Verkehr publishes *Schwerbehindertenparkplätze* under [CC BY 4.0][terms]. | Keep the [source link][city], publisher, licence link and notice of field normalization and coordinate transformation in the delivery. |
| Scope | The [WFS description][cap] specifies public disabled parking. No personal assignments were found in the 122 location names and time fields. | Keep one Point per `gid`, including disabled parking at garages or P+R sites. The general parking feed belongs to [offstreet #739](https://github.com/NIPKaart/offstreet-parking/issues/739). |
| Capacity | 62 points have one bay, 48 have two, eight have three, three have four and one has five. | Preserve 122 points representing 199 bays. Keep the original `anzahlpl` text. Normalize zero as zero and empty or missing capacity as null. |
| Restrictions | Gids 51, 57, 98 and 101 carry time windows. At Prinzenstraße 14, gid 51 reports two bays and a two-hour parking disc condition Monday to Friday, 08:00–17:00. | Retain `standort`, `stadtbez` and `zeitlbeg` verbatim. General access describes the eligible group. Check signage and how core presents the time rules before activation. Suspected personal restrictions stop collection for review. |
| Identity | The [CSV][csv], [GML][gml] and [standalone MOBIDROM feed][nrw] matched on all 122 IDs and capacities. The largest difference in display positions was about 6 cm. Repeated municipal downloads on the same day retained all IDs. | Use the original `gid` string and check it against the GML feature ID. Recheck after the next municipal revision. Never generate individual bays, import the regional copy or use it as fallback. |
| Completeness | The [hits query][hits] returned 122. The full response contained 122 distinct IDs and points. | Use two explicit asynchronous GetFeature requests to the fixed WFS 1.1.0 layer. Verify the count on each run and transform EPSG:25832 with longitude first. Reject incomplete responses, HTML, duplicate IDs and invalid geometry before writing. |
| Currency | The city updates irregularly. Neither response supplies a survey date for each point. | Leave `source_updated_at` null. The retrieval timestamp only dates the export. |

## Local handoff

```bash
uv sync --locked
uv run python -m unittest tests.test_bielefeld
uv run python export.py --city bielefeld --output /tmp/bielefeld.json
```

The [fixture](../tests/fixtures/bielefeld.gml) is a two-feature extract of the municipal GML, with indentation normalized. For [core #1578](https://github.com/NIPKaart/core/issues/1578), the complete export passed an isolated run of the German municipal discovery test on [core aaeaf7d](https://github.com/NIPKaart/core/commit/aaeaf7d1ccb24398e16908491222e3b0c2679ad2) with geographic reference sync, a simulated bucket and PostgreSQL/PostGIS. Repeat intake kept all 122 UUIDs, 199 bays and the original time fields. No community or offstreet records were created. Scheduling, production source approval and publication remain separate.

[city]: https://open-data.bielefeld.de/dataset/schwerbehindertenparkpl%C3%A4tze
[terms]: https://creativecommons.org/licenses/by/4.0/
[ags]: https://www.statistikportal.de/de/gemeindeverzeichnis/05711000
[cap]: https://www.bielefeld01.de/md/WFS/schwerbehindertenparkplatze/01?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetCapabilities
[hits]: https://www.bielefeld01.de/md/WFS/schwerbehindertenparkplatze/01?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=parken_schwerbehinderte_p&resultType=hits
[gml]: https://www.bielefeld01.de/md/WFS/schwerbehindertenparkplatze/01?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=parken_schwerbehinderte_p&SRSNAME=EPSG:25832
[csv]: https://www.bielefeld01.de/md/WFS/schwerbehindertenparkplatze/01?SERVICE=WFS&VERSION=1.1.0&REQUEST=GetFeature&TYPENAME=parken_schwerbehinderte_p&SRSNAME=EPSG:25832&OUTPUTFORMAT=text/csv&NW_INFO=/parken_schwerbehinderte_p_EPSG25832_CSV.csv
[nrw]: https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/behindertenparkplaetze-bielefeld
