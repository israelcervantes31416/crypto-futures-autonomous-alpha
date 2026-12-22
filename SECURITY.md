# Security and privacy

## Report a problem

This repository does not have GitHub's private vulnerability reporting enabled, and it does not publish a security email address.

To report a vulnerability or an unintended disclosure, open an [issue](https://github.com/israelcervantes31416/crypto-futures-autonomous-alpha/issues/new) titled "Private contact request". Say only that you need a private channel. Do not include the details, the affected file, secret values or personal data. I will reply there to agree on one. Responses are best effort.

Ordinary bugs that expose nothing sensitive can go straight to a public issue.

## What is supported

Fixes go to the `main` branch. They cover the [offline quick start](docs/PUBLIC_QUICKSTART.md) and the code that it tests. Those parts need no third-party packages, credentials or network access.

Everything else is kept as a record and does not receive security updates.

## Do not run the retired runtime

These parts were written for a private test account and the author's own computer. Do not start them, schedule them or give them credentials:

- `runtime/`, and any file in `tools/` or `alpha_engine/` whose name contains `canary`, `runtime_tick`, `shadow_tick`, `demo` or `collector`;
- the `acquire` tools and the data modules in `alpha_engine/`, which download market data.

A few other research tools also open network connections. Read a tool before you run it.

The order code cannot tell a rejected order from one whose outcome is unknown, and it does not save each order before sending it. Its hash-chained ledger detects edits, but it does not guarantee that a record survives a crash. [Engineering lineage](wiki/ENGINEERING_LINEAGE.md) has the details.

Keep credentials and local data outside the repository.
