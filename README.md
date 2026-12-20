# hayate-shared

**日本語** | [English](README.en.md)

hayate-shared は、Hayate Reader と Hayate Library が共有する部品を置くリポジトリです。
二つのアプリが使う予定ですが、まだどちらも使っていません。
クレートは crates.io に出さず、使う側が git の `rev` でコミットを固定して取ります。

## 入っている部品

今入っているのは、`crates/hayate-calibre` と `crates/hayate-opds` の 2 つです。
hayate-calibre は Calibre のライブラリにある `metadata.db` から本の情報を、SQLite 本体を使わず、書き換えずに読み出せます。
hayate-opds は渡された OPDS の目録（1.x の Atom と 2.0 の JSON）を、通信せずに読み取ります。
どちらも Hayate Kumihan のコミット 6183479 から写したもので、hayate-calibre は `crates/kumihan/src/calibre.rs` を、hayate-opds は `export.rs` の OPDS の部分と、`epub.rs` と `formats.rs` の一部を元にしています。
クレートのほかに、Hayate シリーズの紹介ページに載せるシリーズの欄の元を `landing/` に置いていて、使い方は [landing/README.md](landing/README.md) にあります。
`landing/` の写しが各リポジトリで古くなっていないかは、ワークフロー「Landing copies」が週に 1 回確かめます。

## 開発

手元で動かすには、Rust 1.96 以上が要ります。
次のコマンドで、書式の検査と lint、テストを動かせます。

```sh
cargo fmt --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
```

## 参加と報告

不具合の報告と機能の要望は [Issues](https://github.com/hayatedayon/hayate-shared/issues/new/choose) から受け付けていて、コードの変更（Pull Request）は、コラボレーターからだけ受け付けています。
詳しい決まりは [CONTRIBUTING.md](CONTRIBUTING.md) に、脆弱性の報告の方法は [SECURITY.md](SECURITY.md) にあり、脆弱性は公開の Issue に書かないでください。

## ライセンス

コードは [MIT ライセンス](LICENSE)で使えます。
ただし、「hayate-shared」などの名称とクレートの名前は MIT ライセンスの対象ではないので、改変したものを配布するときは変えてください（詳しくは [TRADEMARKS.md](TRADEMARKS.md)）。
また、`landing/marks/` の印の画像は MIT ライセンスの対象ではないので、使い方は [TRADEMARKS.md](TRADEMARKS.md) を見てください。
