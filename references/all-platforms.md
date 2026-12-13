# 全平台同步備份 v2
完整同步先依 cross-platform.md 比對方向、可見性與原始碼差異。優先保留本機客製及新版，先對 GitHub 端有授權且已確認的修訂使用原有受保護 Push 流程。不要公開私人技能或私人路徑。公開與私人網站資料遵循 skill-atlas.md 與目前 AUTO_SYNC.md，完成雙掃描、建置、部署、正式驗證及 confirm。保留原定排程。

每次同步 Skill Atlas 也要重新產生技能分類。核對兩份 catalog 的分類 ID、名稱、顏色、來源歸屬、側欄計數和篩選結果，逐一檢查沒有遺漏或重複。來源有可辨識的明示分類時優先，否則依技能用途分類。調整規則要在網站原始碼中保留，下次掃描仍生效。保留瀏覽器自訂分類與手動調整，不可取代或公開私人資料。驗證來源登錄的版本號與說明，沒有版本資料不可推估。

從本技能根目錄執行 Python 3.10+，使用已確認部署的 Skill Atlas checkout、全新本機快取路徑及使用者指定的私人備份根目錄。須有 git、gh 及現有讀取權限。

    python scripts/sync_all.py --atlas "<checkout>" --cache "<cache>" --dest "<backup root>"

預設只盤點及備份。使用者要求套用時加 --apply，以 GitHub 確認的預設分支補齊 Codex 和 Claude Code，既有 .agents 只對齊已安裝項目。可重複指定 --local <名稱> 補入已確認的本機專用技能。名稱相同要先比對來源，必要時給安裝副本獨立名稱，原始 ZIP 保留原文。舊專案、歷史備份與內嵌相依不另啟用。客製差異留存，不直接改動髒工作樹。已審查且解決的差異要複驗。未確認部署、快取過期或有錯誤不可報完整成功。

每個新時間戳保存技能名-local.zip、-claude.zip、-agents.zip、-github.zip 與同步前 -before.zip。synced 保留服務管理的目錄，排除系統內建與 Git 管理資料。skill-atlas-atlas.zip 保存技能目錄、分類對應、候選與部署證據，無登入資訊。還原先核對 manifest.json 的 SHA-256，解壓到新目錄後比對，再依平台選用，切勿將整包私人備份發布。
