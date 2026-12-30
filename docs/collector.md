# Municipal collector

[Back to the README](../README.md)

This collector turns source package collections into complete municipal deliveries for NIPKaart. Packages handle source protocols; the collector maps and delivers records; core owns source approval, review and publication.

## Package collection contract

Package-backed municipal adapters call `parking_collection()` with the source selection and record limit. The package handles requests, pagination and parsing. It returns a complete `ParkingCollection` or raises an error. The collector maps the records, checks geographic bounds and writes the snapshot atomically before delivery to R2. See the [shared package contract](https://github.com/NIPKaart/core/blob/main/docs/development/data-import-contract.md#reusable-package-collection-contract) for the return fields and release order.

`max_records` limits the size of a complete selection. The collector keeps the last valid delivery if retrieval fails, counts disagree or the selection is empty. When the source provides a dataset revision, the package checks it before and after retrieval. For Opendatasoft this is the processing timestamp. Amsterdam has no verified dataset revision, so `source_version` is `None`. A consistent revision does not guarantee a transactional snapshot or current availability.

Capped/inspection methods stay available, but Eindhoven now uses only the v2.1 source endpoint and one `ParkingSpot` model. Its `id` is the original `objectid`; consumers of the old portal `recordid` and `record_timestamp` must migrate with the major package release. Typed `ParkingData` and `Geometry` retain convenient source-field and coordinate access alongside complete `source_attributes`.

## Delivery format

Deliveries use `nipkaart-municipal-2`. Each file carries a `source` block from the dataset registry in [`app/datasets.py`](../app/datasets.py), so core can discover the dataset and an administrator can approve it once ([core ADR 0013](https://github.com/NIPKaart/core/blob/main/docs/adr/0013-discover-dataset-sources-from-deliveries-with-one-time-approval.md)): name, publisher, source URL, SPDX licence (`null` when the source publishes none), terms URL, attribution, ISO country and subdivision with the official municipality code (CBS for the Netherlands, INS for Belgium), bounds and the expected delivery interval. Every position of every record must lie within the bounds. Changing any of these values makes core ask for approval again, except `expected_interval_hours`.

## Source selections

[Düsseldorf](dusseldorf-source-review.md) uses the municipal WFS with `dusseldorf==2.1.0`. It is local-only until the reuse terms for that endpoint are clear.

[Bielefeld](bielefeld-source-review.md) uses municipal WFS 1.1.0 and [Gelsenkirchen](gelsenkirchen-source-review.md) uses the municipal OGC API. Both entries in `REVIEW_DATASETS` are available only to the local exporter. The scheduler and R2 collector continue to use `DATASETS` for municipal delivery.

[Bottrop](https://github.com/NIPKaart/disabled-parking/issues/859) is available for local review with `uv run python export.py --city bottrop --output /tmp/bottrop.json`. Use the [municipal WFS](https://opendata.ruhr/dataset/behindertenparkplatze-in-bottrop) point layer only (Stadt Bottrop, [DL-DE-ZERO 2.0](https://www.govdata.de/dl-de/zero-2-0)). The fixture contains two original points. Keep the full `GmlID` because polygon numbers overlap. Access and capacity are unknown. Keep delivery disabled pending confirmation of access restrictions and ID stability across revisions.

Namur selects the public-road `PMR` records from the city's point dataset. The complete selection covers the published agglomeration, not the entire municipality. Original `identifiant` values are kept; long-term ID stability is not guaranteed by the publisher. General PMR access requires the appropriate parking card and does not imply current availability. Capacity and orientation remain unknown. Original parking-zone hours, dimensions and other claims are preserved in `source_attributes`; they are context, not automatically interpreted as PMR restrictions. `source_updated_at` uses `date_modif`, not portal processing time. The list is indicative and on-site signs remain authoritative.

Amsterdam uses the source `id`, selects general E6a bays and maps orientation to `perpendicular`, `parallel` or `angle`.

Eindhoven selects general E6a parking only and delivers original polygons from `geo_shape`. The package point from `geo_point_2d` remains in the raw claims. Capacity, orientation and observation date are unknown.

Groningen uses the city's licensed WFS directly; there is no existing reusable Groningen package. It selects `TYPE='gehandicapten algemeen' AND ETYPE='E06'`, preserving all polygon rings and source claims. Personally reserved and unknown categories are excluded. Capacity and record-update dates remain unknown. The whole bounded selection must match the WFS counts and a repeated fetch of all claims; only the request-dependent feature IDs may change. IDs are preserved as received, never manufactured from coordinates. Core's municipal identity reconciliation must deploy before this collector is enabled: it retains parking UUIDs and requires explicit review for uncertain links. The source describes monthly updates and coverage of the schilwijken; daily delivery does not establish daily source observations. Source verification and two real delivery identities are recorded in the PR for [#811](https://github.com/NIPKaart/disabled-parking/issues/811).

Antwerpen selects all published disabled-parking polygons with `GISID IS NOT NULL AND GISID <> ''` from layer 585 (`be-antwerpen`, `identified-disabled-all`). On 2026-10-13 the complete layer had 1,848 records, one without GISID; the explicitly agreed identified subset has 1,847. The missing identity is a coverage limitation, never replaced with a row number or invented ID. The package checks source counts, unique GISID/OBJECTID values and two complete ordered reads; missing/duplicate IDs, short pages or observed source changes reject the collection. GISID continuity is not guaranteed by the publisher; OBJECTID only orders retrieval. Source errors preserve existing exports and dataset-specific pending deliveries.

Full WGS84 polygons and all rings remain intact. Capacity distinguishes unknown from zero, source orientation maps to neutral values, and access remains `unknown`: every inspected row says `toegang=Beperkt`, with 25 time-window claims despite the layer description saying no time-window regime. Personally reserved access cannot be distinguished from this field. Core review must assess signage and preserved restrictions before publication. Street and record-update time remain unknown; `EBDD` is not a verified modification timestamp. The publisher describes daily maintenance of a 2018 paid-parking-area inventory, not current observations or full municipal coverage.

Evidence checked 2026-10-13: [municipal GIS layer](https://geodata.antwerpen.be/arcgissql/rest/services/P_Portal/portal_publiek6/MapServer/585), [publisher item and daily cadence](https://www.arcgis.com/sharing/rest/content/items/3b69e4d15fc14fbb86a00d6c636da475?f=json), [Gratis Open Data Licentie](https://www.antwerpen.be/info/gratis-open-data-licentie), and [municipal parking information](https://www.antwerpen.be/parkeren-voor-personen-met-een-handicap). The city's reuse terms require `bron stad Antwerpen`; no verified SPDX identifier is assigned to this licence, so `licence` stays `null`. Delivery/intake evidence belongs to the PR for [#813](https://github.com/NIPKaart/disabled-parking/issues/813). The collector uses the published `antwerpen==2.0.1` release, including the uniform record ID from [package PR #1263](https://github.com/klaasnicolaas/python-antwerpen/pull/1263); the complete collection was introduced in [#1259](https://github.com/klaasnicolaas/python-antwerpen/pull/1259). It is pinned exactly with distribution hashes in the lockfile. Production activation stays at core #1303.

## Retention

Deliveries go to the private EU bucket `nipkaart-imports` under `municipal/<dataset>/`. Core also archives manual uploads there. NDW delivers separately under `proposals/nl-ndw-e6/`. Set one lifecycle rule per prefix:

| Rule name | Prefix | Delete after | Why |
| --- | --- | --- | --- |
| `expire-municipal-catalog` | `municipal/` | 30 days | Well beyond the 7-day core outage window; covers every municipal dataset |
| `expire-proposals` | `proposals/` | 14 days | Keeps proposal snapshots available for replay without unbounded accumulation |

Never add a rule without a prefix: the bucket also holds offstreet deliveries with their own rules (see [offstreet-parking](https://github.com/NIPKaart/offstreet-parking#retention)).

**Dashboard:** R2 → `nipkaart-imports` → Settings → Object lifecycle rules. Add or edit the rule for each prefix. Enter the name and prefix, choose the expiry in the table, and save. If an older rule only covers `municipal/nl-amsterdam/`, replace it with this one.

**To create missing rules with Wrangler** (after `npx wrangler login`; the bucket is in the EU jurisdiction):

```bash
npx wrangler r2 bucket lifecycle add nipkaart-imports expire-municipal-catalog municipal/ --expire-days 30 --jurisdiction eu
npx wrangler r2 bucket lifecycle add nipkaart-imports expire-proposals proposals/ --expire-days 14 --jurisdiction eu
npx wrangler r2 bucket lifecycle list nipkaart-imports --jurisdiction eu
```

## Dependencies

For adapters that use a source package, pin the package to a published version in the `cities` group of [`pyproject.toml`](../pyproject.toml). Regenerate [`uv.lock`](../uv.lock) to capture distribution hashes, run the collector tests and verify a local export for each changed source. The [dataset registry](../app/datasets.py) determines which sources run.

## Source review

Use one compact assessment per source: dataset and check date, then a table with **topic, conclusion, mapping/handling and evidence**, followed by the decision. Cover reuse, access, identity, currency and completeness. Keep evidence in one place and link to it from collector and core documentation. Unknown source values are recorded as unknown; additional publisher confirmation is needed only when the intended mapping or publication claim requires it.

[Dortmund's assessment](dortmund-source-review.md) documents the municipal API used by `de-dortmund` (`oeffentlich-all`). The collector calls `ODPDortmund.parking_collection(access_type=AccessType.PUBLIC)` for `zugang='öffentlich'`, keeps the full portal `recordid` and leaves capacity, orientation and observation date unknown. Core reconciles identity changes. There is no regional fallback. The NRW export omitted 268 of the city's 368 public points.

[Eindhoven's assessment](eindhoven-source-review.md) records accepted public-domain reuse, the E6a selection and the change from points to polygons. The updated source description requires reapproval in core. Dataset IDs have no legacy aliases or automatic migration.

[Stockholm's assessment](stockholm-source-review.md) records the complete 2,294-record source check, real private-R2 delivery and isolated core acceptance. Stockholm retains the feature `id`, original regulation lines and unknown access/capacity/currency; one collapsed component requires explicit geometry review in core. Configure `STOCKHOLM_API_KEY` for collection. Stockholm uses the published package release v2.0.1; the core companion must land before merging/deploying this collector integration.

## Köln

Köln (`de-koeln`, `general-disabled-all`) collects the entire current [municipal layer](https://geoportal.stadt-koeln.de/arcgis/rest/services/verkehr/behindertenparkplaetze/MapServer/0?f=pjson). The package checks exact counts, ordered pages, unique original `id` values and two full reads of all claims; malformed, truncated or changing responses fail without replacing the last export. Source IDs are kept as decimal strings. Their continuity across source rebuilds is not guaranteed; core owns identity reconciliation. The old `objectid` endpoint is not used for deliveries.

Checked 2026-10-14: the [publisher catalog](https://www.offenedaten-koeln.de/api/1/metastore/schemas/dataset/items/b69bcbd9-f6b2-4bc2-a763-118a471f59c9) identifies Stadt Köln, Amt für Verkehrsmanagement and [Datenlizenz Deutschland – Zero 2.0](https://www.govdata.de/dl-de/zero-2-0). The [current municipal parking page](https://www.stadt-koeln.de/artikel/03957/index.html) describes the same map as public disabled parking; a historical publisher response dated 2015-05-28 on the former catalog explicitly described general access for eligible permit holders. General access follows these publisher statements, not the dataset name; literal notes and conditions remain in `source_attributes` and signs on site govern use. Personally reserved parking is outside this published selection; the absence of a row-level access field remains a limitation.

The live selection contains 445 unique source points describing 605 bays, with capacity from `anzahl`. Aggregates stay one source record; no individual bay positions are invented. Unknown capacity stays null and zero stays zero. `bezeichnung` is a location/address label, not a separately verified street, so street stays null. Orientation and record modification/observation dates are unknown. The metadata revision is 2025-11-19 and the JSON distribution revision is 2025-10-13; neither is a verified record observation date. Source maintenance cadence is unspecified; daily collection is the chosen delivery cadence and does not prove current observations or complete municipal coverage. The old catalog URL gives 404; use the current metadata API. Its JSON distribution is licensed Zero 2.0, while the separate WFS distribution names attribution 2.0; this adapter uses the licensed JSON path. The official municipality identity is `de-ags:05315000`, country `DE`, subdivision `DE-NW`. Discovery, approval and publication remain core responsibilities; production activation stays at [core #1303](https://github.com/NIPKaart/core/issues/1303).

## Uniform record identifiers

Each package exposes the original source identifier as `record.id`. The adapter converts it to a string for `external_id` and preserves the original fields in `source_attributes`. Keep leading zeros and the source's choice of identity. For example, Arnhem uses the asset `ID` for identity and retains the auxiliary ArcGIS `OBJECTID` for retrieval checks and provenance.
