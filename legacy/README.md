# Legacy

Archived prototype code. **Do not edit.** Kept only as reference while porting math/algorithms to new services.

- `LibraAppCsharp/` — Wii Balance Board WinForms prototype. Useful only for CoG + sway math reference (`FormMain.cs`, around `infoUpdateTimer_Elapsed`).
- `Stabile-pose/` — Python + C++ pose tracking experiments. Python core to be ported into `services/pose-tracker/`. See PLAN.md "Salvage Strategy" for what to keep / drop.

When everything that needs to be ported has landed in the new tree, this directory will be deleted.
