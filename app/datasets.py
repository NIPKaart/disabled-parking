"""Register deliverable datasets separately from source-specific HTTP clients."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal, Protocol

from app.cities.belgium import antwerpen, namur
from app.cities.germany import (
    bielefeld,
    bottrop,
    dortmund,
    dusseldorf,
    gelsenkirchen,
    koeln,
)
from app.cities.netherlands import amsterdam, arnhem, den_haag, eindhoven, groningen
from app.cities.sweden import stockholm
from app.proposals import PROPOSAL_SOURCES

if TYPE_CHECKING:
    from collections.abc import Callable

    from app.records import Collection


class Source(Protocol):
    """Produce normalized records and explicit evidence of a complete selection."""

    async def collect(self) -> Collection:
        """Retrieve a complete selection or raise without delivering partial data."""


@dataclass(frozen=True)
class SourceDescription:
    """How core recognises, attributes and approves a dataset (core ADR 0013)."""

    name: str
    publisher: str
    source_url: str
    licence: str | None
    terms_url: str
    attribution: str
    country: str
    subdivision: str
    municipality_scheme: str
    municipality_code: str
    municipality_name: str
    bounds: tuple[float, float, float, float]
    expected_interval_hours: int

    def as_dict(self) -> dict[str, object]:
        """Return the `source` block sent in every delivery."""
        return {
            "name": self.name,
            "publisher": self.publisher,
            "source_url": self.source_url,
            "licence": self.licence,
            "terms_url": self.terms_url,
            "attribution": self.attribution,
            "area": {
                "country": self.country,
                "subdivision": self.subdivision,
                "municipality": {
                    "scheme": self.municipality_scheme,
                    "code": self.municipality_code,
                    "name": self.municipality_name,
                },
            },
            "bounds": list(self.bounds),
            "expected_interval_hours": self.expected_interval_hours,
        }


@dataclass(frozen=True)
class Dataset:
    """One delivery identity, selection and isolated collector state location."""

    code: str
    selection: str
    source: Callable[[], Source]
    description: SourceDescription
    admission: Literal["candidate", "active", "rejected"] = "candidate"


# Licences and terms verified on the publication pages on 2026-09-28.
DATASETS = {
    "dortmund": Dataset(
        admission="active",
        code="de-dortmund",
        selection="oeffentlich-all",
        source=dortmund.Municipality,
        description=SourceDescription(
            name="Dortmund öffentliche Behindertenstellplätze",
            publisher="Stadt Dortmund, Tiefbauamt",
            source_url="https://open-data.dortmund.de/explore/dataset/fb66-behindertenstellplaetze/",
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Dortmund, Tiefbauamt; Behindertenstellplätze; "
                "Datenlizenz Deutschland - Zero 2.0; genormaliseerd door NIPKaart. "
                "Capaciteit en waarnemingsdatum onbekend. Bebording ter plaatse "
                "is leidend."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05913000",
            municipality_name="Dortmund",
            bounds=(7.28, 51.40, 7.68, 51.64),
            expected_interval_hours=24,
        ),
    ),
    "koeln": Dataset(
        admission="active",
        code="de-koeln",
        selection="general-disabled-all",
        source=koeln.Municipality,
        # Current layer, publisher response and reuse terms checked 2026-10-14.
        description=SourceDescription(
            name="Köln allgemeine Behindertenparkplätze",
            publisher="Stadt Köln, Amt für Verkehrsmanagement",
            source_url="https://www.offenedaten-koeln.de/api/1/metastore/schemas/dataset/items/b69bcbd9-f6b2-4bc2-a763-118a471f59c9",
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Köln, Amt für Verkehrsmanagement; allgemeine "
                "Behindertenparkplätze; Datenlizenz Deutschland - Zero 2.0; "
                "genormaliseerd door NIPKaart. Bronpunten kunnen meerdere plaatsen "
                "omvatten. Bron-ID-continuïteit en waarnemingsdatum onbekend; "
                "bebording ter plaatse is leidend."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05315000",
            municipality_name="Köln",
            bounds=(6.75, 50.80, 7.20, 51.10),
            expected_interval_hours=24,
        ),
    ),
    "antwerpen": Dataset(
        admission="active",
        code="be-antwerpen",
        selection="identified-disabled-all",
        source=antwerpen.Municipality,
        # Layer, source claims and reuse terms checked on 2026-10-13.
        description=SourceDescription(
            name="Antwerpen parkeerplaatsen voor personen met een handicap",
            publisher="Stad Antwerpen",
            source_url="https://geodata.antwerpen.be/arcgissql/rest/services/P_Portal/portal_publiek6/MapServer/585",
            licence=None,
            terms_url="https://www.antwerpen.be/info/gratis-open-data-licentie",
            attribution=(
                "bron stad Antwerpen; parkeerplaatsen voor personen met een handicap; "
                "Gratis Open Data Licentie Vlaanderen v. 1.0; "
                "genormaliseerd door NIPKaart. Alleen records met GISID. "
                "Broninventarisatie betaald parkeerareaal; geen gemeentebrede dekking. "
                "Toegang en venstertijden behouden; bebording ter plaatse is leidend."
            ),
            country="BE",
            subdivision="BE-VAN",
            municipality_scheme="be-ins",
            municipality_code="11002",
            municipality_name="Antwerpen",
            bounds=(4.25, 51.10, 4.60, 51.40),
            expected_interval_hours=24,
        ),
    ),
    "groningen": Dataset(
        admission="active",
        code="nl-groningen",
        selection="gehandicapten-algemeen-e06-all",
        source=groningen.Municipality,
        # Publisher, licence and monthly source revision checked 2026-10-13.
        description=SourceDescription(
            name="Groningen algemene gehandicaptenparkeervakken",
            publisher="Gemeente Groningen",
            source_url="https://data.groningen.nl/dataset/parkeervakken-gemeente-groningen",
            licence="CC-BY-4.0",
            terms_url="https://data.groningen.nl/dataset/parkeervakken-gemeente-groningen",
            attribution=(
                "Gemeente Groningen; Parkeervakken gemeente Groningen; "
                "TYPE=gehandicapten algemeen en ETYPE=E06; "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/); "
                "genormaliseerd door NIPKaart. Dekking volgens bron: schilwijken. "
                "Bron-ID's wisselen; core beoordeelt locatiekoppelingen. "
                "Bebording ter plaatse is leidend."
            ),
            country="NL",
            subdivision="NL-GR",
            municipality_scheme="nl-cbs",
            municipality_code="GM0014",
            municipality_name="Groningen",
            bounds=(6.40, 53.05, 6.85, 53.45),
            expected_interval_hours=24,
        ),
    ),
    "den-haag": Dataset(
        admission="active",
        code="nl-den-haag",
        selection="algemeen-wfs-all",
        source=den_haag.Municipality,
        # Official map WFS and access constraints checked on 2026-10-13.
        description=SourceDescription(
            name="Den Haag algemene gehandicaptenparkeerplaatsen",
            publisher="Gemeente Den Haag",
            source_url=(
                f"{den_haag.SOURCE_URL}?service=WFS&version=2.0.0&request=GetFeature"
                f"&typeName={den_haag.FEATURE_TYPE}&outputFormat=application/json"
            ),
            licence=None,
            terms_url=(
                f"{den_haag.SOURCE_URL}?service=WFS&version=2.0.0"
                "&request=GetCapabilities"
            ),
            attribution=(
                "Gemeente Den Haag; algemene gehandicaptenparkeerplaatsen, "
                "gemeentelijke centroiden; genormaliseerd door NIPKaart. "
                "Werkingstijden en beperkingen behouden in bronclaims; "
                "bebording ter plaatse is leidend."
            ),
            country="NL",
            subdivision="NL-ZH",
            municipality_scheme="nl-cbs",
            municipality_code="GM0518",
            municipality_name="'s-Gravenhage",
            bounds=(4.20, 52.00, 4.43, 52.13),
            expected_interval_hours=24,
        ),
    ),
    "stockholm": Dataset(
        admission="active",
        code="se-stockholm",
        selection="prorelsehindrad-all",
        source=stockholm.Municipality,
        description=SourceDescription(
            name="Stockholm parkeringsföreskrifter för rörelsehindrade",
            publisher="Stockholms stad, Trafikkontoret",
            source_url="https://openparking.stockholm.se/LTF-Tolken/v1/prorelsehindrad/all",
            licence=None,
            terms_url="https://openstreetws.stockholm.se/home/",
            attribution=(
                "Stockholms stad, Trafikkontoret; prorelsehindrad. "
                "Lokala trafikföreskrifter, inte enskilt verifierade "
                "parkeringsplatser. "
                "Skyltningen på plats gäller; giltighet och villkor bevaras i källdata."
            ),
            country="SE",
            subdivision="SE-AB",
            municipality_scheme="se-scb",
            municipality_code="0180",
            municipality_name="Stockholm",
            bounds=(17.70, 59.20, 18.30, 59.50),
            expected_interval_hours=24,
        ),
    ),
    "amsterdam": Dataset(
        admission="active",
        code="nl-amsterdam",
        selection="e6a-all",
        source=amsterdam.Municipality,
        description=SourceDescription(
            name="Amsterdam algemene gehandicaptenparkeerplaatsen",
            publisher="Gemeente Amsterdam",
            source_url="https://api.data.amsterdam.nl/v1/parkeervakken/parkeervakken/",
            licence="CC0-1.0",
            terms_url="https://data.overheid.nl/dataset/318a98b8-ef87-4335-9674-f5405f2bc4be",
            attribution=(
                "Gemeente Amsterdam; parkeervakken E6a; capaciteit is een schatting."
            ),
            country="NL",
            subdivision="NL-NH",
            municipality_scheme="nl-cbs",
            municipality_code="GM0363",
            municipality_name="Amsterdam",
            bounds=(4.65, 52.2, 5.15, 52.5),
            expected_interval_hours=24,
        ),
    ),
    "arnhem": Dataset(
        admission="active",
        code="nl-arnhem",
        selection="e6a-all",
        source=arnhem.Municipality,
        # Publisher, licence and daily cadence checked on 2026-10-07.
        description=SourceDescription(
            name="Arnhem gehandicaptenparkeervakken E6a",
            publisher="Gemeente Arnhem",
            source_url="https://geo.arnhem.nl/arcgis/rest/services/OpenData/Parkeervakken/MapServer/0",
            licence="CC-BY-4.0",
            terms_url="https://data.overheid.nl/dataset/parkeervakken-arnhem",
            attribution=(
                "Gemeente Arnhem; Parkeervakken, selectie RVV_SOORT=E6a; "
                "genormaliseerd door NIPKaart; "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). "
                "Aanvullende bordtekst behouden; bebording ter plaatse is leidend."
            ),
            country="NL",
            subdivision="NL-GE",
            municipality_scheme="nl-cbs",
            municipality_code="GM0202",
            municipality_name="Arnhem",
            bounds=(5.80, 51.93, 6.02, 52.09),
            expected_interval_hours=24,
        ),
    ),
    "eindhoven": Dataset(
        admission="active",
        code="nl-eindhoven",
        selection="gehandicapten-all",
        source=eindhoven.Municipality,
        # The source says public domain but identifies no verified SPDX licence.
        description=SourceDescription(
            name="Eindhoven algemene gehandicaptenparkeerplaatsen",
            publisher="Gemeente Eindhoven",
            source_url="https://data.eindhoven.nl/explore/dataset/parkeerplaatsen/",
            licence=None,
            terms_url="https://data.eindhoven.nl/explore/dataset/parkeerplaatsen/information/",
            attribution=(
                "Gemeente Eindhoven, algemene gehandicaptenparkeerplaatsen (E6a)."
            ),
            country="NL",
            subdivision="NL-NB",
            municipality_scheme="nl-cbs",
            municipality_code="GM0772",
            municipality_name="Eindhoven",
            bounds=(5.32, 51.35, 5.62, 51.52),
            expected_interval_hours=24,
        ),
    ),
    "namur": Dataset(
        admission="active",
        code="be-namur",
        selection="pmr-all",
        source=namur.Municipality,
        # Source licence, official PMR selection and INS code checked 2026-10-07.
        description=SourceDescription(
            name="Namur stationnement PMR en voirie",
            publisher="Ville de Namur",
            source_url="https://data.namur.be/explore/dataset/namur-parking-emplacements/",
            licence="CC-BY-4.0",
            terms_url="https://data.namur.be/terms/terms-and-conditions/",
            attribution=(
                "Ville de Namur; Namur - Parking - Emplacements (points); "
                "sélection PMR, normalisée par NIPKaart; "
                "CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/). "
                "Couverture de l'agglomération; liste indicative, "
                "la signalisation sur place fait foi."
            ),
            country="BE",
            subdivision="BE-WNA",
            municipality_scheme="be-ins",
            municipality_code="92094",
            municipality_name="Namur",
            bounds=(4.70, 50.35, 5.05, 50.60),
            expected_interval_hours=24,
        ),
    ),
    "gelsenkirchen": Dataset(
        admission="active",
        code="de-gelsenkirchen-public",
        selection="reviewed-public",
        source=gelsenkirchen.Municipality,
        description=SourceDescription(
            name="Behindertenparkplätze der Stadt Gelsenkirchen",
            publisher="Geodatenmanagement der Stadt Gelsenkirchen",
            source_url="https://gelsenkirchen.opendata.ruhr/dataset/behindertenparkplatze-der-stadt-gelsenkirchen",
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Gelsenkirchen, Behindertenparkplätze, "
                "Datenlizenz Deutschland - Zero 2.0. "
                "Genormaliseerd door NIPKaart. Capaciteit en meetdatum onbekend."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05513000",
            municipality_name="Gelsenkirchen",
            bounds=gelsenkirchen.BOUNDS,
            expected_interval_hours=24,
        ),
    ),
    "bielefeld": Dataset(
        admission="active",
        code="de-bielefeld",
        selection="parken-schwerbehinderte-p-all",
        source=bielefeld.Municipality,
        description=SourceDescription(
            name="Schwerbehindertenparkplätze",
            publisher="Stadt Bielefeld - Amt für Verkehr",
            source_url="https://open-data.bielefeld.de/dataset/schwerbehindertenparkpl%C3%A4tze",
            licence="CC-BY-4.0",
            terms_url="https://creativecommons.org/licenses/by/4.0/",
            attribution=(
                "Stadt Bielefeld - Amt für Verkehr, Schwerbehindertenparkplätze, "
                "CC BY 4.0. NIPKaart hat die Koordinaten von EPSG:25832 nach "
                "EPSG:4326 transformiert und die Felder normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05711000",
            municipality_name="Bielefeld",
            bounds=bielefeld.BOUNDS,
            expected_interval_hours=24,
        ),
    ),
    "bottrop": Dataset(
        admission="rejected",
        code="de-bottrop",
        selection="behindertenparkplaetze-punkte",
        source=bottrop.Municipality,
        description=SourceDescription(
            name="Behindertenparkplätze in Bottrop",
            publisher="Stadt Bottrop - Amt für Informationsverarbeitung (12)",
            source_url="https://opendata.ruhr/dataset/behindertenparkplatze-in-bottrop",
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Stadt Bottrop, Behindertenparkplätze in Bottrop, "
                "Datenlizenz Deutschland - Zero - Version 2.0. "
                "Punktlayer durch NIPKaart ausgewählt und normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05512000",
            municipality_name="Bottrop",
            bounds=(6.85, 51.49, 7.02, 51.64),
            expected_interval_hours=24,
        ),
    ),
    "dusseldorf": Dataset(
        admission="rejected",
        code="de-duesseldorf",
        selection="behplz-general",
        source=dusseldorf.Municipality,
        description=SourceDescription(
            name="Allgemeine Behindertenparkplätze in Düsseldorf",
            publisher="Landeshauptstadt Düsseldorf, Amt für Verkehrsmanagement",
            source_url="https://opendata.duesseldorf.de/dataset/30461a52-22ed-4f8f-a75b-d22ea8ce8b45/resource/a3b426f0-9bd8-4d07-960f-ad962933aa16",
            licence="DL-DE-ZERO-2.0",
            terms_url="https://www.govdata.de/dl-de/zero-2-0",
            attribution=(
                "Landeshauptstadt Düsseldorf, Amt für Verkehrsmanagement, "
                "Allgemeine Behindertenparkplätze in Düsseldorf, "
                "Datenlizenz Deutschland - Zero - Version 2.0. "
                "Von NIPKaart normalisiert."
            ),
            country="DE",
            subdivision="DE-NW",
            municipality_scheme="de-ags",
            municipality_code="05111000",
            municipality_name="Düsseldorf",
            bounds=dusseldorf.BOUNDS,
            expected_interval_hours=24,
        ),
    ),
}


def source_names(*, local: bool = False) -> list[str]:
    """Only active sources may deliver. Candidates may export locally."""
    allowed = {"active", "candidate"} if local else {"active"}
    return [
        *(name for name, dataset in DATASETS.items() if dataset.admission in allowed),
        *(
            name
            for name, source in PROPOSAL_SOURCES.items()
            if source.ADMISSION in allowed
        ),
    ]
