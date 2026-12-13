# hayate-shared

hayate-shared は、Hayate Reader と Hayate Library が共有する部品を置くリポジトリです。
二つのアプリが使う予定ですが、まだどちらも使っていません。
このリポジトリは非公開で、crates.io にも出しません。

## 入っている部品

今入っているのは、`crates/hayate-calibre` だけです。
hayate-calibre は Calibre のライブラリにある `metadata.db` から本の情報を、SQLite 本体を使わず、書き換えずに読み出せます。

## 開発

手元で動かすには、Rust 1.96 以上が要ります。
次のコマンドで、書式の検査と lint、テストを動かせます。

```sh
cargo fmt --check
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
```
