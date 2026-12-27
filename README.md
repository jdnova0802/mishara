# Gate external Signed Tree Head

Append-only `sth.json` for [Gate](https://github.com/jdnova0802/mishara).

This branch is a copy of the live Merkle signed tree head on GitHub — not the origin host (Render). A stranger fetches `sth.json` and compares it to `/.well-known/external-sth.json` on the Gate host. MATCH means the host is not equivocating; DIVERGED means two different roots.

This lives as the `gate-sth` branch of `jdnova0802/mishara` because a dedicated `jdnova0802/gate-sth` repository could not be created from the available GitHub credentials (user PAT 401, GitHub App cannot create repos). The fetch target is still GitHub, not the Gate process.
