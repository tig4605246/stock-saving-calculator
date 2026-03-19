# External Integrations

**Analysis Date:** 2026-03-19

## APIs & External Services

**None detected** - This is a standalone desktop application with no external API integrations.

## Data Storage

**Databases:**
- None - All calculations are performed in-memory with no persistent database

**File Storage:**
- Local filesystem only
- CSV export via `filedialog.asksaveasfilename()` to user-selected location
- No cloud storage integration

**Caching:**
- None

## Authentication & Identity

**Auth Provider:**
- None - No authentication system implemented
- Single-user local desktop application

## Monitoring & Observability

**Error Tracking:**
- None - Errors displayed via `tkinter.messagebox.showerror()`

**Logs:**
- No logging framework used
- Errors output to stderr via Tkinter message boxes only

## CI/CD & Deployment

**Hosting:**
- None - Distributed as single Python source file
- No cloud deployment

**CI Pipeline:**
- None

## Environment Configuration

**Required env vars:**
- `MPL_CJK_FONT` (optional) - Path to a CJK font file (.ttf/.otf) for Chinese character rendering in matplotlib charts

**Secrets location:**
- Not applicable - No secrets or credentials in this application

## Webhooks & Callbacks

**Incoming:**
- None

**Outgoing:**
- None

---

*Integration audit: 2026-03-19*
