# Third-party notices

agent-office is licensed under the Apache License 2.0 ([LICENSE](LICENSE)).

The developers' muttering lines (`prototype/dev-mutters.js`) were supplied by the owner, who confirmed on 2026-11-29 that they were written by the owner or generated with AI tools and are free to use. Names of AI tools and cloud services in them are replaced by generic words.

agent-office has no package dependencies. The relay (`live/relay.py`) and the tests use only the Python standard library, and the pages are self-contained HTML files.

Checked on 2026-11-29 for the files that are published:

- No package manifest or lock file (`package.json`, `pyproject.toml`, `requirements*.txt` and similar).
- No script, style sheet or module loaded from another origin; the publishing pipeline fails if one is added.
- No embedded images, fonts or `data:` URIs, and no separate image, font or media files. The pages draw with CSS and canvas and name system font families, which are not redistributed.

The prototype was made by the owner in an earlier personal project, partly with AI assistance, and moved here. It contains no code or assets copied from third parties (confirmed by the owner on 2026-11-29).
