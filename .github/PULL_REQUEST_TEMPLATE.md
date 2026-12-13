## 変更の内容 / Summary

何を、なぜ変えたかを書いてください。

## 確認したこと / Checks

- [ ] `cargo +stable fmt --check` と `cargo +stable clippy --workspace --all-targets --locked -- -D warnings` を通しました。
- [ ] `cargo +1.96 test --workspace --locked` と、`cargo deny check`（`--all-features` でも）を通しました。
- [ ] 公開する API や、同じ入力に対する結果を変えたときは、版 `X.Y.Z` の Y を上げ、使う側の直し方をこの本文に書きました。
