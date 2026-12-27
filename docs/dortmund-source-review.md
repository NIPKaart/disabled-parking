# Dortmund source assessment

Checked **2026-12-27** · Stadt Dortmund, Tiefbauamt · `fb66-behindertenstellplaetze` · [Issue #858](https://github.com/NIPKaart/disabled-parking/issues/858)

**Use the municipal API for a collector.** It returned 368 public points. The NRW export contained 100 of those points and missed 268. A switch to NRW during a municipal outage would make 73% of the selection appear to have disappeared. Keep the last complete snapshot instead.

| Topic | Conclusion | Mapping / handling | Evidence |
| --- | --- | --- | --- |
| Access | The city publishes disabled parking. All 368 rows had `zugang` equal to `öffentlich`. Every NRW description also started with `öffentlich`. | Filter explicitly on `zugang='öffentlich'` so future non-public rows stay out. Preserve the access claim. Signs on site govern use. | [City metadata][metadata], [filtered count][count], [NRW JSON][nrw] |
| Completeness | Four municipal pages returned 100 + 100 + 100 + 68 rows. Two full filtered exports and the unfiltered export agreed with the ordered pages, including all IDs and fields. | Check the reported total on every page and reject incomplete reads or duplicate IDs. The count describes the published selection on the check date. | [Ordered page][page], [filtered export][export], [unfiltered export][all] |
| Geometry | All 368 municipal GeoJSON features were distinct points. All 100 NRW display coordinates matched municipal points exactly. Only 226 distinct `strassenname` values occurred. | Keep each original point in longitude, latitude order, including multiple points at one address. Capacity is unknown. | [GeoJSON][geo], [NRW JSON][nrw] |
| Identity | Explicitly selecting `recordid` exposed 368 unique portal IDs. Each mapped to the same point across pages, exports and a separate v1 read. The default v2.1 fields omit the ID. | Preserve the full string, including leading zeros. This verifies repeatability within one revision. Recheck continuity after a publisher refresh before assuming permanent identity. | [Selected fields][ids], [v1 records][v1], [single record][one] |
| NRW identity | The 100 distinct NRW IDs all matched `parking-disabled-dortmund-` followed by the concatenated integer parts of longitude × 100000 and latitude × 100000. | A coordinate correction can change such an ID. Do not derive IDs for the missing points or join future snapshots by coordinates. | [NRW JSON][nrw] |
| Reuse | Both distributions specify Datenlizenz Deutschland – Zero 2.0. NRW lists it on the JSON resource. | Retain Stadt Dortmund / Tiefbauamt as provenance and `DL-DE-ZERO-2.0` as the licence. | [City metadata][metadata], [NRW catalogue][catalogue], [terms][terms] |
| Currency | The city reports processing on 2026-09-09. The NRW publication is dated 2026-12-23. Neither establishes when an individual point was surveyed. | Leave record update dates unknown. The newer publication still omits points. | [City metadata][metadata], [NRW JSON][nrw] |

## Reproduce the comparison

1. Request [the first filtered page][page] with `select=*,recordid`, `where=zugang='öffentlich'`, `order_by=recordid` and `limit=100`. Increase `offset` by 100 until reaching `total_count`. Compare the concatenated results with the [full export][export] using the same selection and ordering.
2. Compare the set of `geo_point_2d` pairs `(lon, lat)` against `parkingPublicationLight.parkingSite[].locationAndDimension.coordinatesForDisplay` pairs `(longitude, latitude)` without rounding. The intersection contained 100 points, with 268 city-only and zero NRW-only points.
3. Compare the NRW set with the city's [unfiltered first page][first] without specifying an order. The sets matched exactly on the check date. This observation does not establish how NRW retrieves the data. Default ordering can change.

This assessment covers source selection only. See the collector documentation for registration. Approval and publication remain separate. [Back to collector documentation](collector.md).

[metadata]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze
[count]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/records?where=zugang%3D%27%C3%B6ffentlich%27&limit=1
[page]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/records?select=%2A%2Crecordid&where=zugang%3D%27%C3%B6ffentlich%27&order_by=recordid&limit=100&offset=0
[export]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/exports/json?select=%2A%2Crecordid&where=zugang%3D%27%C3%B6ffentlich%27&order_by=recordid
[all]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/exports/json?select=%2A%2Crecordid&order_by=recordid
[geo]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/exports/geojson?where=zugang%3D%27%C3%B6ffentlich%27
[ids]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/exports/json?select=recordid%2Cgeo_point_2d%2Czugang&where=zugang%3D%27%C3%B6ffentlich%27&order_by=recordid
[v1]: https://open-data.dortmund.de/api/records/1.0/search/?dataset=fb66-behindertenstellplaetze&rows=500&refine.zugang=%C3%B6ffentlich
[one]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/records/55c5c811e96cdf76efac7feb438e42ce2d3ab130
[nrw]: https://www.mobilitaetsdaten.nrw/api/systemadapter-mobilithek-exporter/behindertenparkplaetze-dortmund.json
[catalogue]: https://www.mobilitaetsdaten.nrw/api/ckan/en/dataset/behindertenparkplaetze-dortmund
[terms]: https://www.govdata.de/dl-de/zero-2-0
[first]: https://open-data.dortmund.de/api/explore/v2.1/catalog/datasets/fb66-behindertenstellplaetze/records?limit=100
