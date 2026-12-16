# hayate-shared

[日本語](README.md) | **English**

hayate-shared is the repository for the components that Hayate Reader and Hayate Library share.
Both apps are expected to use them, but neither does yet.
The crates are not published on crates.io; the apps pin a commit of this repository with a git `rev`.

## What is inside

There are two crates: `crates/hayate-calibre` and `crates/hayate-opds`.
hayate-calibre reads book information from the `metadata.db` of a Calibre library, without native SQLite and without writing to the database.
hayate-opds reads an OPDS catalog (1.x Atom and 2.0 JSON) handed over as bytes, and never touches the network.
Both were copied from Hayate Kumihan at commit 6183479: hayate-calibre from `crates/kumihan/src/calibre.rs`, and hayate-opds from the OPDS part of `export.rs` and parts of `epub.rs` and `formats.rs`.
Besides the crates, the source of the series section of the Hayate product pages is kept in `landing/`; its usage is in [landing/README.md](landing/README.md) (in Japanese).

## Development

You need Rust 1.96 or later.
These commands run the format check, lint and tests:

```sh
cargo fmt --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
```

## Contributing and reporting

Please report bugs and request features through [Issues](https://github.com/hayatedayon/hayate-shared/issues/new/choose).
We accept pull requests with code changes from collaborators only.
The rules are in [CONTRIBUTING.md](CONTRIBUTING.md), and how to report a vulnerability is in [SECURITY.md](SECURITY.md); please do not describe a vulnerability in a public issue.

## License

The code is available under the [MIT License](LICENSE).
However, names such as "hayate-shared" and the crate names are not covered by the MIT License, so change them if you distribute a modified version (see [TRADEMARKS.md](TRADEMARKS.md) for details).
Also, the mark images in `landing/marks/` are not covered by the MIT License; see [TRADEMARKS.md](TRADEMARKS.md) for how to use them.
