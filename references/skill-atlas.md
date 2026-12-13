# Skill Atlas skill catalog synchronization

Use this workflow when the user asks to compare or update Skill Atlas, including after a skill
update if the user asks to synchronize the website. The existing site is
https://ai-skill-atlas.vercel.app/ and the private application repo is
https://github.com/prayer168/ai-skill-atlas. This is distinct from the public science-portal.

1. Identify the current app checkout, its Git origin, branch, clean status and latest default
   branch. Preserve unrelated changes; do not reset, stash, or overwrite them. Read the current
   `docs/AUTO_SYNC.md` in the repository before acting, since it owns the actual sync contract.
   Do not assume a historical machine-specific path exists on the current computer.
2. Compare requested locally maintained skills with their verified GitHub repo and path, then
   compare GitHub sources with the deployed public and owner-only catalogs. Preserve identities
   for same-name skills from different sources. Compare actual file content, not merely names or
   timestamps, and describe the scope of the comparison. Distinguish an absent public entry from
   an absent private entry; do not infer that a private entry is missing without reading it.
   Do not expose private repo names, URLs or content in public files. Do not publish private
   skills or change visibility. Do not execute skill contents.
3. GitHub default branches are the website's source, not arbitrary installed directories.
   A request to update the website does not by itself authorize overwriting a skill's source
   repo with a divergent local copy or publishing a private skill. If source ownership, target,
   visibility, or direction is ambiguous, report that item and ask for the missing choice;
   continue independent safe work. Follow the main skill's backup and protected Push/Pull
   workflow only when the actual source update is authorized and its conditions are satisfied.
4. For website synchronization, use the current repository's `sync.py prepare`, test, build,
   `audit-build`, `bundle`, deployment, verification and `confirm` steps specified in
   `docs/AUTO_SYNC.md`. Preserve the existing owner-only skill catalog, V2 candidate/checksum,
   and `.private/sites.json`; never substitute an empty or partial file. Confirm the baseline
   and every required input are complete and trustworthy. The handoff ZIP with only historical
   summaries is not the missing historical report or a private snapshot. If a required input is
   missing, truncated, stale, or cannot be recovered and verified, stop before changing the
   deployed site and report precisely what is missing. Do not manufacture evidence or bypass
   scanner, privacy, fingerprint, or build checks.
5. Only publish the public snapshot files permitted by the app's sync contract; keep all private
   data, credentials, and reports out of Git and public artifacts. Do not recreate credentials,
   change permissions, or modify the existing schedule for a routine sync. Do not treat a push
   or deployment request as verification: verify the production alias, public entry points and
   anonymous denial of private APIs as specified by the current app workflow, then confirm the
   successful deployment. Report counts, added/changed items, blocked items, validation results,
   and separately whether the live website was actually updated.

The app's existing workflow may depend on a machine-specific checkout and an external historical
evidence directory. Locate the real data or request its location when unavailable. Do not treat
an old handoff document's provisional governance HOLD as authorization to weaken or replace the
current production sync procedure.

For each catalog refresh also apply the category, count, version, and description checks in [all-platforms.md](all-platforms.md).
