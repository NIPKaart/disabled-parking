<!-- Banner -->
![alt Banner of the disabled parking project](assets/banner_disabled_parking.png)

<!-- PROJECT SHIELDS -->
[![GitHub Activity][commits-shield]][commits]
[![GitHub Last Commit][last-commit-shield]][commits]
[![Linting][linting-shield]][linting-url]

[![License][license-shield]](LICENSE)
[![Contributors][contributors-shield]][contributors-url]

[![Forks][forks-shield]][forks-url]
[![Stargazers][stars-shield]][stars-url]
[![Issues][issues-shield]][issues-url]

The [NIPKaart](https://nipkaart.nl) collector uploads complete snapshots of [active municipal datasets](app/datasets.py) to private Cloudflare R2 for review in core. [Location proposals](app/proposals/__init__.py) follow a separate delivery path.

## Run

Copy `.env.example` to `.env`, fill in the private R2 bucket endpoint and credentials, set `STOCKHOLM_API_KEY` from [Stockholm key registration](https://openparking.stockholm.se/Home/Key), then start:

```bash
chmod 600 .env
docker compose up -d --build
docker compose logs --tail 100 -f collector
```

Each dataset runs daily and retries failures independently. Set `COLLECTOR_INTERVAL_SECONDS` to change the interval. Keep the data volume during updates: **do not use `docker compose down -v`**, which deletes pending deliveries.

## Local export

Use Python 3.14+ and [uv](https://docs.astral.sh/uv/). Local exports require no R2 credentials.

```bash
uv sync --locked
uv run python export.py --help
uv run python export.py --city dortmund --output /tmp/dortmund.json
```

Replace `dortmund` with any `--city` value shown by `--help` and choose an output path. The CLI also lists [local review datasets](docs/collector.md#source-selections), which are available through `export.py` only. For Stockholm, set `STOCKHOLM_API_KEY` in the process environment. The `ndw` option exports [location proposals](#ndw-location-proposal-delivery).

Exports are for source review; publication requires approval in core. See the [collector documentation](docs/collector.md) for source selections and limitations.

### NDW location proposal delivery

The scheduler collects and delivers NDW daily using the same interval as municipal datasets. Run `uv run python collector.py --city ndw --directory /data` for a one-off delivery. NDW uses the private `proposals/` prefix and retains the exact pending file on upload failure. [Core intake](https://github.com/NIPKaart/core/issues/1486) tracks processing these deliveries into location proposals.

The NDW current-state API returns the national placed E6 selection in one response. It supplied no independent record total in the live check. The collector checks the complete response, unique IDs and the count before delivery, and holds drops over 20% against its last acknowledged snapshot. It retains typed under-sign evidence and omits all raw under-sign text. See [ADR 0015](https://github.com/NIPKaart/core/blob/main/docs/adr/0015-ingest-location-proposal-sources.md).

## Development

Apply the [shared admission policy](https://github.com/NIPKaart/core/blob/main/docs/development/integration-contracts.md#admission-policy-for-external-parking-data) in this repository. Record evidence, reuse rights and the decision in the source issue or PR. Set `admission` on municipal datasets or `ADMISSION` on proposal modules. Only `active` sources enter scheduling, R2 delivery and retries. A `rejected` source is also excluded from the local export CLI. Core separately approves intake and publication.

Register municipal datasets in [`app/datasets.py`](app/datasets.py). New municipal datasets default to `candidate` for local export. Register location proposal sources in [`app/proposals/__init__.py`](app/proposals/__init__.py) and keep their implementations in the corresponding country package.

```bash
uv run python -m unittest discover -s tests -v
uv run pre-commit run --all-files
```

See the [collector documentation](docs/collector.md) for package responsibilities, source limitations and R2 retention, and the [core delivery contract](https://github.com/NIPKaart/core/blob/main/docs/development/data-import-contract.md) for mappings, registration and review requirements.

## Contributing

Report bugs or propose a new source through [GitHub issues][issues-url]. For code changes, run the development checks above and open a pull request.

## License

[MIT](LICENSE)

<!-- MARKDOWN LINKS & IMAGES -->
[contributors-shield]: https://img.shields.io/github/contributors/nipkaart/disabled-parking.svg
[contributors-url]: https://github.com/nipkaart/disabled-parking/graphs/contributors
[forks-shield]: https://img.shields.io/github/forks/nipkaart/disabled-parking.svg
[forks-url]: https://github.com/nipkaart/disabled-parking/network/members
[stars-shield]: https://img.shields.io/github/stars/nipkaart/disabled-parking.svg
[stars-url]: https://github.com/nipkaart/disabled-parking/stargazers
[issues-shield]: https://img.shields.io/github/issues/nipkaart/disabled-parking.svg
[issues-url]: https://github.com/nipkaart/disabled-parking/issues
[license-shield]: https://img.shields.io/github/license/nipkaart/disabled-parking.svg
[commits-shield]: https://img.shields.io/github/commit-activity/y/nipkaart/disabled-parking.svg
[commits]: https://github.com/nipkaart/disabled-parking/commits/main
[last-commit-shield]: https://img.shields.io/github/last-commit/nipkaart/disabled-parking.svg
[linting-shield]: https://github.com/nipkaart/disabled-parking/actions/workflows/linting.yaml/badge.svg
[linting-url]: https://github.com/nipkaart/disabled-parking/actions/workflows/linting.yaml
