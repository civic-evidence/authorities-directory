# Methodology

1. **Download** each source declared in `sources.yml` and store the retrieval date.
2. **Normalise** records to `schema/authority.schema.json`.
3. **Link** authorities to Local Administrative Units (LAU) by official codes.
4. **Resolve** (planned) a point to its LAU with point-in-polygon on open administrative boundaries, from a source chosen after a licence check, then to the authorities linked to that LAU and to supra-municipal authorities (for example heritage authorities by territorial competence).
5. **Validate** every record against the schema and run consistency checks (duplicates, missing contacts, unmatched LAU).
6. **Release** a dated, versioned dataset with a change log of added, removed and modified authorities.
