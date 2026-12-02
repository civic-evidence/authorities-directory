# authorities-directory

Reproducible open directory of the **public authorities competent for environmental reports** (municipalities, heritage authorities, environmental police and others). **Jurisdiction resolution** from a GPS point using open administrative boundaries is planned.

Used by [civic-evidence](https://github.com/civic-evidence/engine) and by any tool that needs to answer: *who must receive a report about this place?*

> Status: **pre-release**. The Italian directory is built from official open registries: 7,886 municipalities and 45 heritage offices (see `data/it/report.md`).

## Principles

1. **Only public sources.** Every record is derived from an official open registry; sources and licenses are listed in `sources.yml`.
2. **Reproducible.** The pipeline rebuilds the dataset from scratch; the retrieval date of the sources is in the build report (`data/it/report.md`). Versioned, dated releases are planned.
3. **Traceable.** Every record keeps the identifier and retrieval date of its source.
4. **No personal data.** Only institutional contact points.

## Layout

| Path | Content |
|---|---|
| `sources.yml` | Declared sources, licenses and attribution |
| `schema/authority.schema.json` | Record schema |
| `pipeline/` | Download, normalisation and build scripts |
| `data/` | Generated datasets, committed in this repository |
| `docs/` | Methodology and per-country notes |

## Countries

| Country | Status |
|---|---|
| Italy | Available (pre-release) |
| Second and third EU country | Planned |

## Use of generative AI

A large language model coding assistant was used in preparing this repository (pipeline, schema and documentation). The data come only from the official sources listed in `sources.yml`. The maintainers are responsible for the result and review the changes.

Rules for new contributions are in [CONTRIBUTING.md](CONTRIBUTING.md#generative-ai).

## License

Code: [EUPL-1.2](LICENSE). Data: license of each source as declared in `sources.yml`, with the required attribution.
