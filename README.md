# authorities-directory

Reproducible open directory of the **public authorities competent for environmental reports** (municipalities, heritage authorities, environmental police and others), with **jurisdiction resolution** from a GPS point using open administrative boundaries.

Used by [civic-evidence](https://github.com/civic-evidence/engine) and by any tool that needs to answer: *who must receive a report about this place?*

> Status: **pre-release**. The current Italian directory (about 8,000 bodies) is being rebuilt from official open registries.

## Principles

1. **Only public sources.** Every record is derived from an official open registry; sources and licenses are listed in `sources.yml`.
2. **Reproducible.** The pipeline rebuilds the dataset from scratch; releases are versioned and dated.
3. **Traceable.** Every record keeps the identifier and retrieval date of its source.
4. **No personal data.** Only institutional contact points.

## Layout

| Path | Content |
|---|---|
| `sources.yml` | Declared sources, licenses and attribution |
| `schema/authority.schema.json` | Record schema |
| `pipeline/` | Download, normalisation and build scripts |
| `data/` | Generated datasets (published as release assets) |
| `docs/` | Methodology and per-country notes |

## Countries

| Country | Status |
|---|---|
| Italy | In progress |
| Second and third EU country | Planned |

## Use of generative AI

In November 2026, before publication, a large language model coding assistant (Claude by Anthropic, through Claude Code) was used extensively in this repository to write the data pipeline, the schema, the validation script and the documentation. The data come only from the official sources listed in `sources.yml`. The maintainers are responsible for the result and review the changes.

Rules for new contributions are in [CONTRIBUTING.md](CONTRIBUTING.md#generative-ai).

## License

Code: [EUPL-1.2](LICENSE). Data: license of each source as declared in `sources.yml`, with the required attribution.
