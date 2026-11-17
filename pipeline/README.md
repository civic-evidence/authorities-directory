# pipeline

| Script | Purpose |
|---|---|
| `build_it.py` | Italy: downloads IndicePA and Istat (`--download`), builds `data/it/authorities.json`, `data/it/enti_pec.csv`, `data/it/report.md` |
| `validate.py` | Validates every `data/*/authorities.json` against `schema/authority.schema.json` |

```sh
pip install -r pipeline/requirements.txt
python pipeline/build_it.py --download
python pipeline/validate.py
```

Rules applied by `build_it.py`: municipalities joined to Istat by cadastral code; ordinary email kept only for office or function addresses; Soprintendenze linked to provinces named in their title, regional units to the remaining provinces of the region, city units (Napoli, Roma) to the single municipality. Every case that needs manual review is listed in `report.md`.
