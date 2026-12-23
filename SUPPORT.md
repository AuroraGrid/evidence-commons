# Evidence Commons reproducibility and support

Evidence Commons is a local, fictional-practice demonstrator, not a hosted service, compliance certification, or independent authorization system. There is no account or paid API requirement.

## Installation and troubleshooting

- Use the named release package and matching checksum from [the published v0.3.0 release](https://github.com/AuroraGrid/evidence-commons/releases/tag/v0.3.0). Follow [INSTALL.md](INSTALL.md) for Python 3.10 or later, local browser setup and exact SHA-256 verification. Do not substitute an auto-generated source ZIP. Stop if the file digest differs.
- The demonstrator requires no third-party Python packages. Run the local server as documented; if the browser does not open, use only the printed loopback address. Do not expose the local service through a tunnel or public host. Stop using Ctrl+C.
- The source repository has an offline synthetic regression command: `python -B -m unittest discover -s tests -v`. Its CI currently uses Python 3.12. The command checks repository fixtures, not independent human trial results, full platform coverage, or operational authorization.
- If the interactive interface is inaccessible, the text-only practice route in [README.md](README.md) is available without browser or Python. Review [LIMITATIONS.md](LIMITATIONS.md) for unverified assistive-technology coverage and local report-retention limits.

## Reporting a reproducible issue

For a non-sensitive bug in the public fictional exercises, use the [repository issues](https://github.com/AuroraGrid/evidence-commons/issues) page. Include the package version, operating system and Python/browser versions, public fictional exercise identifier, precise reproduction steps, expected and observed behavior, and a minimal redacted error if relevant.

Do not post real records, personal information, credentials, unpublished reviewer exercises, private customer data, or unredacted reports. Do not include a suspected sensitive security exposure in a public issue; use an already established authorized private contact route instead. Do not test arbitrary external systems.

This guide does not imply a paid support obligation, response-time guarantee or an expanded license. Existing [LICENSE](LICENSE), [release notes](RELEASE_NOTES.md) and [limitations](LIMITATIONS.md) remain unchanged. No independent trial, adoption, certification or accessibility conformance is claimed.
