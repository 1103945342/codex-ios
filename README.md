# codex for iOS

[OpenAI Codex](https://github.com/openai/codex) — the terminal coding agent —
built for iOS on custom firmware and installed as `codex`. One arm64 build,
packaged for both **roothide** and **rootless** bootstraps.

This is an iOS packaging of [openai/codex](https://github.com/openai/codex):
the build fetches upstream at a pinned commit, applies the patches in
`patches/`, and cross-compiles the CLI and its `codex-code-mode-host` sidecar
for `aarch64-apple-ios` on GitHub Actions.

## Install

Grab the `.deb` for your bootstrap from [Releases](../../releases):

| your bootstrap | download |
| -------------- | -------- |
| rootless (Dopamine, palera1n rootless) | `wiki.qaq.codex_<version>_iphoneos-arm64.deb` |
| roothide (RootHide Dopamine) | `wiki.qaq.codex_<version>_iphoneos-arm64e.deb` |

The architecture field names the **bootstrap layout**, not the CPU — both
packages carry the same arm64 binary. If you are unsure which you have, ask the
device: `dpkg --print-architecture`.

Install it with your package manager or `dpkg -i`, then run `codex` in a
terminal on device. Requires iOS 15 or later and a bootstrap that provides a
shell.

## What this repository is

Packaging, not a fork. There is no application source here: `make source`
fetches openai/codex at the commit in `configuration/upstream.env`, applies
`patches/`, and `make debs` produces both packages. V8 is built jitless from
the matching pinned `rusty_v8` source; no Direct fallback or placeholder host
is substituted.

The Rust binary is **not** linked with RootHide's libvroot. C tools in the
bootstrap (git, bash) can keep writing `/bin/sh` on roothide because vroot
rewrites those APIs at compile time; this process talks to libSystem directly,
so it has to probe for the bootstrap's shell. See `AGENTS.md`.

## Releases are automatic

`Follow upstream` runs every day at 00:00 UTC: it pins the newest stable
`openai/codex` release, checks that `patches/` still apply, commits, tags, and
starts `Release`, which builds both packages on a macOS runner and publishes
them here with `SHA256SUMS` and a generated `depiction.json` (the changelog
Sileo shows).

## Build it yourself

Needs macOS with Xcode, Rust (rustup), plus `ldid` and `dpkg`
(`brew install ldid dpkg`).

```sh
make check     # scripts, config, patch set
make debs      # both packages + SHA256SUMS, into build/Packages
```

`make help` lists the rest.

## Credits

Codex is by OpenAI. This repository only packages it; the iOS patches and the
packaging scripts are MIT.
