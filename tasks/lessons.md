# Lessons Learned & Pattern Repository

## Pola & Catatan Sesi
- **Pattern 1: PreToolUse Telemetry Hooks**
  - **Issue**: Folder `.bak` atau subfolder lain di dalam `~/.gemini/config/plugins/` otomatis diindeks oleh Antigravity CLI sebagai plugin aktif. Jika path di file hook berisi path Windows yang tidak valid atau tanda kutip ganda, Node.js akan crash pada setiap pemanggilan tool.
  - **Resolution**: Hapus folder backup atau pindahkan ke luar direktori `plugins`.
- **Pattern 2: Kepatuhan Aturan Kerja (RULES.md & prompt sakti)**
  - Mengedepankan *Think Before Coding*, *Simplicity First*, *Surgical Changes*, dan *Goal-Driven Execution*.
  - Menggunakan `tasks/todo.md` dengan verifikasi eksplisit di setiap tahapan.
