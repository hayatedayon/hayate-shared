# セキュリティポリシー / Security Policy

hayate-shared と、これを使う人の安全を守るためのご協力に感謝します。

Thank you for helping keep hayate-shared and the people who use it safe.

## サポート対象 / Supported versions

セキュリティ修正は `main` の最新のコミットに対して行い、クレートは crates.io に出さず、Hayate Reader と Hayate Library が `main` のコミットを `rev` で固定して取るので、修正は、使う側が `rev` を上げたときに届きます。
古いコミットを使っている場合は、`main` の最新でも再現するかを確かめてください。

Security fixes are made against the latest commit of `main`. The crates are not published on crates.io, and Hayate Reader and Hayate Library pin a commit of `main` with `rev`, so a fix reaches them when they raise their `rev`. If you are using an older commit, please check whether the issue still reproduces with the latest `main`.

## 脆弱性の報告 / Reporting a vulnerability

脆弱性を見つけた場合は、ほかの利用者を危険にさらさないよう、公開の Issue には書かず、GitHub の [Private vulnerability reporting](https://github.com/hayatedayon/hayate-shared/security/advisories/new) から非公開で報告してください。
影響と想定される攻撃の流れ、再現に使う `metadata.db` か OPDS の目録（可能であれば）、確認したコミットと OS・Rust の版を書いていただくと、確認しやすくなります。
修正が `main` に入ったあと、報告者と調整したうえで、報告された脆弱性を GitHub Security Advisory として公開しますので、クレジットへの掲載を希望される場合は、報告の際にお知らせください。

If you find a vulnerability, please do not open a public issue, so that other users are not put at risk. Use [GitHub private vulnerability reporting](https://github.com/hayatedayon/hayate-shared/security/advisories/new) instead. Details that make a report easier to check are the impact and how an attacker could exploit it, the `metadata.db` or OPDS catalog that triggers it if possible, and the commit and the operating system and Rust version you tested. Once the fix is in `main`, the issue is disclosed as a GitHub Security Advisory in coordination with the reporter, and if you would like to be credited, please mention it in your report.

## 設計方針 / Design goals

hayate-shared は Calibre の `metadata.db` と OPDS の目録を、誰でも作れる信頼できない入力として扱い、細工されたものによって、ライブラリのフォルダの外にあるファイルの読み取り、ネットワークへの通信とファイルへの書き込み、メモリや CPU の枯渇、読み取りの途中の panic による呼び出し側の異常終了が起きないように設計しています。
ただし、OPDS 1.x の解析は依存の `quick-xml` に頼っていて、読み取る大きさと数に上限を置いて被害の範囲は抑えていても、依存側の脆弱性そのものは防げません。

hayate-shared treats a Calibre `metadata.db` and an OPDS catalog as untrusted input that anyone can craft, and is designed so that a crafted one cannot cause a file outside the library folder to be read, network access or file writes, memory or CPU exhaustion, or a panic in the middle of reading that crashes the caller. However, parsing OPDS 1.x relies on the dependency `quick-xml`; limits on the size and number of what is read keep the damage contained, but vulnerabilities in the dependency itself cannot be prevented.
