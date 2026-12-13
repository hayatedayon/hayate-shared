# コントリビューションガイド / Contributing

hayate-shared に関心を持っていただき、ありがとうございます。**不具合の報告と機能の要望を歓迎します。** 日本語・英語のどちらでも構いません。

Thank you for your interest in hayate-shared! **Bug reports and feature requests are welcome.** Japanese or English is fine.

コードの変更（Pull Request）は、コラボレーターからのみ受け付けていて、それ以外の人からの Pull Request は、内容にかかわらずクローズします。
直し方の案や翻訳の申し出は、Issue に書いてください。

Code changes (pull requests) are accepted from collaborators only; pull requests from anyone else are closed regardless of their content. If you have an idea for a fix or would like to offer a translation, please describe it in an issue.

- [バグ報告・機能要望 / Bugs and feature requests](#バグ報告機能要望--bugs-and-feature-requests)
- [開発環境とチェック / Development setup and checks](#開発環境とチェック--development-setup-and-checks)
- [CI](#ci)
- [依存の更新 / Updating dependencies](#依存の更新--updating-dependencies)
- [Pull Request](#pull-request)
- [リリースとライセンス / Releases and license](#リリースとライセンス--releases-and-license)

## バグ報告・機能要望 / Bugs and feature requests

[Issues](https://github.com/hayatedayon/hayate-shared/issues/new/choose) から、クレートで読んだ `metadata.db` か OPDS の目録と、起きたことと、期待したことを書いて報告してください。
Issue に添付したファイルは誰でも見られるので、添付できるのは、自分で作ったものなど公開してよいものだけで、自分のライブラリの `metadata.db` や、購入した本の情報は添付しないでください。
脆弱性は公開の Issue に書かず、[SECURITY.md](SECURITY.md) の手順で報告してください。

Create one from [Issues](https://github.com/hayatedayon/hayate-shared/issues/new/choose), and describe the `metadata.db` or OPDS catalog you read with the crates, what happened, and what you expected. Files attached to an issue are public, so attach only files that may be shared, such as ones you made yourself; please do not attach the `metadata.db` of your own library or information about books you bought. Do not describe a vulnerability in a public issue; report it as described in [SECURITY.md](SECURITY.md).

## 開発環境とチェック / Development setup and checks

手元にはビルドとテスト用の Rust 1.96 以上（`rust-version`）と、clippy と rustfmt 用の stable の Rust と、cargo-deny があれば、CI と同じ次のチェックを動かせます。

You need Rust 1.96 or later (`rust-version`) for building and testing, stable Rust for clippy and rustfmt, and cargo-deny; with them you can run the same checks as CI:

```sh
git clone https://github.com/hayatedayon/hayate-shared.git
cd hayate-shared
cargo +stable fmt --check
cargo +stable clippy --workspace --all-targets --locked -- -D warnings
cargo +1.96 check --workspace --all-targets --locked
cargo +1.96 test --workspace --locked
cargo deny check
cargo deny --all-features check
```

秘密情報とワークフローの検査には、betterleaks・actionlint・shellcheck・zizmor を使い、`tools/install-ci-tools.sh` が、版と SHA-256 を固定して公式のリリースから `.tools/bin/` に入れるので、CI と同じ版が手元でも動きます。

The secret scan and the workflow lint use betterleaks, actionlint, shellcheck and zizmor. `tools/install-ci-tools.sh` installs them into `.tools/bin/` from the official releases at pinned versions and SHA-256 sums, so the same versions as CI run on your machine.

```sh
tools/install-ci-tools.sh betterleaks actionlint shellcheck zizmor   # linux の x86_64 のみ / linux x86_64 only
.tools/bin/betterleaks git --no-banner --redact --config .betterleaks.toml --log-opts=--all .
.tools/bin/betterleaks dir --no-banner --redact --config .betterleaks.toml .
.tools/bin/actionlint -shellcheck .tools/bin/shellcheck
GH_TOKEN=$(gh auth token) .tools/bin/zizmor --no-progress .
```

## CI

Pull Request と `main` への push で、GitHub Actions が書式と lint（Lint）、最低の Rust の版でのビルドとテスト（Test）、依存の勧告・ライセンス・取得元（Dependencies）、秘密情報の検査（Secret scan）、ワークフローの検査（Workflow lint）、Pull Request の依存の差分のレビュー（Dependency review）を動かし、`CI success` がそれらをまとめて、`main` の保護で必須にする唯一の検査になっています。

On every pull request and every push to `main`, GitHub Actions runs formatting and lint (Lint), build and tests on the minimum Rust version (Test), advisories, licenses and sources of dependencies (Dependencies), the secret scan (Secret scan), the workflow lint (Workflow lint), and a review of a pull request's dependency changes (Dependency review). `CI success` aggregates them and is the only check that branch protection requires for `main`.

## 依存の更新 / Updating dependencies

Dependabot が毎週月曜の 9 時（JST）に、Cargo と GitHub Actions のそれぞれで minor と patch の更新を 1 つの Pull Request にまとめて開き、`CI success` が通ると自動でマージされますが、メジャー更新は、名前が `-review` で終わるグループで届き、自動ではマージされません。
メジャー更新は変更履歴の破壊的変更を読み、作業ブランチで 1 つずつ上げて、上げ終えたら Dependabot の Pull Request を閉じます。
新しい依存を足すときは、`cargo deny check` と `cargo deny --all-features check` を通し、`deny.toml` のライセンスの許可を広げません。

Every Monday at 09:00 JST Dependabot opens one pull request each for Cargo and GitHub Actions that groups the minor and patch updates, and it is merged automatically once `CI success` passes; major updates arrive in a group whose name ends with `-review` and are not merged automatically. For a major update, read the breaking changes in the changelog, apply the updates on a working branch one at a time, and close the Dependabot pull request when you are done. When you add a dependency, pass `cargo deny check` and `cargo deny --all-features check`, and do not widen the licenses allowed in `deny.toml`.

## Pull Request

`main` から作業ブランチを作り、変更に合わせて各モジュールの `#[cfg(test)]` にテストを足し、「開発環境とチェック」のコマンドを通してから、[Conventional Commits](https://www.conventionalcommits.org/ja/v1.0.0/) の形のコミットメッセージで Pull Request を出してください。

Branch off `main`, add tests in each module's `#[cfg(test)]` to match your change, pass the commands in "Development setup and checks", and open the pull request with commit messages in the [Conventional Commits](https://www.conventionalcommits.org/) format.

## リリースとライセンス / Releases and license

配布するのは `main` のコミットだけで、Hayate Reader と Hayate Library がそれを `rev` で固定して取るので、`main` に入れたコミットは書き換えず、変更の入れ方と版の上げ方は [リリースの手順](docs/RELEASING.md) に従ってください。
コラボレーターによる変更は、このプロジェクトと同じ [MIT ライセンス](LICENSE)で提供されるものとします。

All this repository distributes is the commits of `main`, which Hayate Reader and Hayate Library pin with `rev`, so never rewrite a commit that is in `main`, and follow the [release guide](docs/RELEASING.md) for how to land a change and raise the version. Changes contributed by collaborators are licensed under the project's [MIT License](LICENSE).
