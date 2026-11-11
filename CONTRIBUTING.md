# Contributing to authorities-directory

Thank you for your interest. Contributions of code, documentation, translations, data and bug reports are welcome.

## Ground rules

- Be respectful: this project follows the [Code of Conduct](CODE_OF_CONDUCT.md).
- Discuss larger changes in an issue before opening a pull request.
- Do not include personal data, real reports, secrets or credentials in issues, commits, fixtures or test data.

## Workflow

1. Fork the repository and create a branch from `main`.
2. Use [Conventional Commits](https://www.conventionalcommits.org/) for commit messages (`feat:`, `fix:`, `docs:`, `chore:`, `refactor:`, `test:`).
3. Add or update tests and documentation.
4. Make sure the CI is green, including the REUSE licensing check.
5. Open a pull request using the template. At least one maintainer review is required.

## Licensing of contributions

By contributing you agree that your contribution is licensed under the license of the file you are changing (EUPL-1.2 for code unless stated otherwise). Every new file must carry an SPDX header, for example:

```
# SPDX-FileCopyrightText: 2026 Piantando S.r.l. Societa Benefit and contributors
# SPDX-License-Identifier: EUPL-1.2
```

Run `reuse lint` before pushing.

## Reporting bugs

Open an issue with the bug template. For security issues follow [SECURITY.md](SECURITY.md).
