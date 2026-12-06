# Codex, Claude Code and GitHub synchronization

Use this when the user requests synchronization across these environments. This is an agent
workflow; `scripts/Sync-CodexSkill.ps1` currently supports Codex paths and GitHub, not a Claude
mode. Do not imply a single script or background schedule synchronizes all destinations.

1. Identify the requested skill packages and actual directories: Codex typically uses
   `~/.codex/skills/<name>` and Claude Code `~/.claude/skills/<name>`; inspect explicit project
   paths and existing configuration if applicable. Check `~/skill-sync/skills.json` for repo,
   target and nested-copy mappings. A symlink, nested skill, renamed skill, plugin, or private
   repo is not necessarily an independent public repo. Resolve the actual source, repo default
   branch, visibility and package path before writing.
2. Compare source and destination package files, including referenced supporting resources;
   exclude Git metadata and separately identify local configuration and untracked changes.
   For Git checkouts inspect status, origin and divergence. Show additions, changes and conflicts
   per destination. If both local copies differ and the authoritative version is unclear, ask
   which source to use instead of assuming the most recent timestamp wins. Never discard changes.
3. Before overwriting any installed copy, create a dated backup of that actual package, verify it
   can be read, and record its path. The existing `Backup` mode covers a Codex package only;
   back up Claude Code packages separately. Preserve `.git` and local-only configuration; do not
   delete, stash, overwrite, or replace a dirty checkout without reconciling the changes. Validate
   paths before copying, copy only the selected package, then compare file hashes and validate
   `SKILL.md` and relative references. If a target is absent, create it only when in scope.
4. When the requested direction includes GitHub, use the existing protected Push/Pull workflow
   for Codex packages, after confirming the intended direction and repo. A Claude-only source
   needs its own verified staging and backup; do not feed a different directory to a script that
   assumes a Codex target. Keep unrelated files and commits, integrate nonconflicting remote
   changes, stop on conflicts, and never force-push or make a private repo public. Use the
   existing `skill-sync` configuration only for verified mappings. Its bulk runner can stash or
   replace targets and update itself, so inspect its actual scope and behavior before use; do
   not run it as a shortcut for one skill or claim it is nondestructive.
5. If Skill Atlas is also requested, continue with `skill-atlas.md` after the intended GitHub
   default-branch source is current. Keep GitHub, Codex, Claude Code, the teaching portal, and
   Skill Atlas results separate; a successful Git push does not mean installations or a website
   have updated. State commits, backup locations, comparison scope, validation and any blockers.
