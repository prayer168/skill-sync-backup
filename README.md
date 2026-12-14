# Skill Sync Backup

**版本 / Version: 2.2.1**

GitHub：[prayer168/skill-sync-backup](https://github.com/prayer168/skill-sync-backup)

## 繁體中文

**2.2.1（2026-12-14）Submodule 容錯續跑保護**：`Sync-CodexSkill.ps1` 在 `BackupAll`／`BackupGitHub` 遇到含 Git submodule（`160000` gitlink）的儲存庫時，改為記錄警告並跳過該 repo 的 GitHub 封存，繼續備份其餘所有 GitHub 技能儲存庫，同時維持 `Partial` 狀態與報告記錄不隱匿漏項。

**2.2.0（2026-12-14）完整更新與備份閉環**：每次建立或更新自建技能時，標準流程涵蓋六處目標一次收尾——① 推送並核對 GitHub 技能 repo → ② 同步本機三處副本（`.codex`／`.claude`／`.agents`）→ ③ 更新黑熊數位教材入口（`prayer168/science-portal`）並驗證線上頁與回寫本機副本 → ④ 依 `docs/AUTO_SYNC.md` 同步並驗證 Skill Atlas 網站 → ⑤ 執行全量 `BackupAll` 備份至 Google Drive 並產出繁中報告 → ⑥ 分項回報各目標結果。

[2.1 雲端驗證](references/drive-verification.md) 支援核對 Google Drive 伺服器檔案的父層、相對路徑、大小與 SHA-256。需有授權的 Drive 連線。驗證報告另存於備份之外。

[2.0 全平台同步與分類備份](references/all-platforms.md) 以 Python 3.10+ 逐份檢查 ZIP 與 Git blob，記錄同步前後差異。

這個 Codex 技能協助備份、比對與同步自建技能。可依任務處理 Codex、Claude Code、GitHub、黑熊老師自然科學數位教材中心的技能清單，以及 [Skill Atlas](https://ai-skill-atlas.vercel.app/) 技能網站。

- **Codex 與 GitHub：**使用內附 PowerShell 腳本查詢、備份、拉取或推送技能。推送前須確認來源、方向和 GitHub 儲存庫，並備份本機版本。
- **Claude Code：**技能依 `references/cross-platform.md` 比對並備份指定套件，再處理 Claude Code 與其他目標的同步。使用 scripts/sync_all.py 跨平台備份與同步。
- **Skill Atlas：**依 `references/skill-atlas.md` 與網站當前的 `docs/AUTO_SYNC.md`，比對 GitHub 來源、更新公開及私人技能快照，並執行必要驗證與部署。所需私人資料或基線不完整時會停止，避免覆蓋既有資料。
- **備份：**依設定產生具日期時間的備份與繁體中文報告；保留來源差異、私人可見性及各目標的處理結果。

### 環境需求

Windows、PowerShell、Git、已登入的 GitHub CLI，以及可存取的備份資料夾。預設備份位置為 `G:\我的雲端硬碟\000000000backup\0000000000數位教材\skill`；腳本參數可調整目錄。

### 使用方式

在 Codex 中要求「用 skill-sync-backup 備份技能」、「比對並同步 Codex、Claude Code 與 GitHub 的指定技能」，或「更新 Skill Atlas 技能網站」。請指定技能與同步方向；有衝突或來源不明時會先釐清。

下列命令僅涵蓋腳本實際支援的 Codex／GitHub 功能：

```powershell
$syncScript = "$env:USERPROFILE\.codex\skills\skill-sync-backup\scripts\Sync-CodexSkill.ps1"
pwsh -File $syncScript -Mode Status
pwsh -File $syncScript -Mode BackupAll
pwsh -File $syncScript -Mode BackupGitHub
pwsh -File $syncScript -SkillName "skill-sync-backup" -Mode Backup
pwsh -File $syncScript -SkillName "skill-sync-backup" -Repo "prayer168/skill-sync-backup" -Mode Pull
pwsh -File $syncScript -SkillName "skill-sync-backup" -Repo "prayer168/skill-sync-backup" -Mode Push -Force
```

`Push -Force` 表示確認以本機技能內容更新 GitHub，不是 Git 的 force push。同步前應檢查遠端變更；每次備份會產生報告。`~/skill-sync` 是另一個 GitHub → 本機的工具，可能暫存或替換既有目錄，使用前須檢查其設定與影響範圍。

## English

This Codex skill helps back up, compare, and synchronize user-maintained skills. Depending on the request, it handles Codex, Claude Code, GitHub, the Black Bear science teaching portal's skill listing, and the [Skill Atlas](https://ai-skill-atlas.vercel.app/) catalog.

- **Codex and GitHub:** The included PowerShell script supports status, backup, pull, and push. Verify the source, direction, and repository and back up before replacement.
- **Claude Code:** The agent follows `references/cross-platform.md` to compare and back up the selected package before synchronizing it. Use scripts/sync_all.py for cross-platform archives and alignment.
- **Skill Atlas:** Follow `references/skill-atlas.md` and the website repository's current `docs/AUTO_SYNC.md` to compare GitHub sources, update the public and private snapshots, and verify deployment. Stop when required private data or baselines are unavailable.
- **Backups:** Dated archives and Traditional Chinese reports document what was backed up, while preserving source differences and private visibility.

### Requirements and usage

Windows, PowerShell, Git, authenticated GitHub CLI, and access to the backup folder are required. The default backup root is `G:\我的雲端硬碟\000000000backup\0000000000數位教材\skill`; script arguments allow overriding paths. Ask Codex to use this skill and specify the package and intended synchronization direction. The PowerShell examples above cover the script's Codex and GitHub modes only.

`Push -Force` confirms the intended local-to-GitHub update; it is not a Git force push. Check remote changes first. The separate `~/skill-sync` tool synchronizes GitHub to local machines and can stash changes or replace directories, so inspect its configuration and scope before running it.
