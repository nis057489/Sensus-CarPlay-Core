/* log.c - the log. A line goes into memory and a thread takes it to the disk five times a second, so writing one costs no time
 * where it is written. Every run has a file of its own in data\out, and only the last ones are kept. Nothing private belongs into a line.
 * From SensusMirror. If the app gives a name for it, the lines also go to the folder that all apps share (ihu/applog.h), where a log collector finds them. */
#include "internal.h"
#include "../ihu/applog.h"
#include "menu.h"
#include "size.h"

#define ROOM (512 * 1024u)
#define FILE_MOST (6u * 1024 * 1024)                   /* then only what matters, and nothing after twice that */
#define RUNS 3
enum { FLUSH_MS = 200, NORMAL = 251 };                  /* NORMAL: a thread's own priority; a smaller number is more urgent */
const core_app *core;
static wchar_t g_out[300];
static lock lk;
static char *mem;
static u32 put_at, got_at, lost, written;
static volatile u32 on_disk;                           /* up to where of put_at */
static wchar_t file[340];
static HANDLE out = INVALID_HANDLE_VALUE;
static int started, run;
static HANDLE wake;

static void put_line(const char *t, u32 n)             /* with the lock: two pieces at most, where the memory ends and begins again */
{
  u32 to = put_at % ROOM, first = ROOM - to < n ? ROOM - to : n;
  memcpy(mem + to, t, first); memcpy(mem, t + first, n - first);
  put_at += n;
}

void log_line(int level, const char *f, ...)
{
  char t[1100];
  u32 now = GetTickCount();
  va_list ap;
  if (!started) return;
  int n = fmt(t, sizeof t, "%5d.%03d %s ", now / 1000, now % 1000, level == LOG_ERROR ? "ERROR" : level == LOG_INFO ? "     " : "    .");
  va_start(ap, f);
  n += fmt_v(t + n, (int)sizeof t - n - 2, f, ap);
  va_end(ap);
  t[n] = 0;
  lock_in(&lk);
  if ((level != LOG_DETAIL || written < FILE_MOST) && written < 2 * FILE_MOST) {
    t[n++] = '\r'; t[n++] = '\n';
    if (ROOM - (put_at - got_at) < (u32)n) lost++; else put_line(t, (u32)n);
  }
  lock_out(&lk);
}

/* Only the log's own thread moves got_at, and nobody writes between that and put_at: so the lock is held for the two numbers, and not while this is copied */
static void to_disk(void)
{
  static char piece[16384];
  for (;;) {
    u32 n, l, from = got_at % ROOM, first;
    lock_in(&lk); n = put_at - got_at; l = lost; lost = 0; lock_out(&lk);
    if (n > sizeof piece) n = sizeof piece;
    first = ROOM - from < n ? ROOM - from : n;
    memcpy(piece, mem + from, first); memcpy(piece + first, mem, n - first);
    while (n && piece[n - 1] != '\n') n--;            /* whole lines */
    lock_in(&lk); got_at += n; lock_out(&lk);
    DWORD put;
    if (l) { char t[80]; int k = fmt(t, sizeof t, "ERROR [log] %u lines lost here: too many at once\r\n", l); WriteFile(out, t, (DWORD)k, &put, 0); applog_write(t, (unsigned)k); }
    if (!n) return;
    trace(PATH_DISK);
    if (out != INVALID_HANDLE_VALUE) { WriteFile(out, piece, n, &put, 0); FlushFileBuffers(out); }
    trace(PATH_DISK_DONE);
    written += n;
    on_disk = got_at;                                  /* log_sync() does not wait for the other file */
    applog_write(piece, n);                             /* does nothing if applog_start() was not called or failed */
  }
}

/* a crash: written straight to the file, as there may be no later. The addresses are counted from ihu_main, whose place is in the log. */
static void say_crash(void **info)
{
  static int count;
  static char t[900];
  const DWORD *r = info[0], *c = info[1];              /* EXCEPTION_RECORD; CONTEXT: flags, r0 to r12, sp, lr, pc, psr */
  DWORD put;
  if (count++ > 5 || out == INVALID_HANDLE_VALUE) return;
  int n = fmt(t, sizeof t, "\r\nERROR [crash] code %x at %x, address %x %x\r\n", r[0], r[3], r[4] ? r[5] : 0, r[4] > 1 ? r[6] : 0);
  for (int i = 1; i <= 17; i++) n += fmt(t + n, (int)sizeof t - n, "%s=%x ", i == 14 ? "sp" : i == 15 ? "lr" : i == 16 ? "pc" : i == 17 ? "psr" : i > 10 ? "r1+" : "r", c[i]);
  n += fmt(t + n, (int)sizeof t - n, "\r\nthis program's ihu_main is at %x; stack:", (u32)ihu_main);
  if (c[14] && !(c[14] & 3)) for (int i = 0; i < 24 && ((c[14] + 4u * (u32)i) & 0xFFF || !i); i++) n += fmt(t + n, (int)sizeof t - n, " %x", ((const DWORD *)c[14])[i]);
  n += fmt(t + n, (int)sizeof t - n, "\r\n");
  WriteFile(out, t, (DWORD)n, &put, 0);
  FlushFileBuffers(out);
  applog_write(t, (unsigned)n);
}
static LONG on_crash(void **info)
{
  const DWORD code = *(const DWORD *)info[0];
  int ends = code >> 30 == 3 && code != 0xE06D7363;    /* not a C++ throw, which is caught */
  if (ends) display_crashed();                         /* first of all: the driver display is the car's again */
  say_crash(info);
  if (ends) { size_crashed(); menu_crashed(); }        /* and what the next iPhone is told, and DiPO.exe is not left waiting: these may take a moment */
  return 0;                                            /* EXCEPTION_CONTINUE_SEARCH */
}

static DWORD log_thread(void *unused)
{
  (void)unused;
  touch_stack(6);
  for (;; WaitForSingleObject(wake, FLUSH_MS)) to_disk();
  return 0;
}

/* The logs, also to a USB stick on which somebody has made the folder that the app names: nothing goes to any other stick. A thread of its own,
 * as a stick may be slow. Of this run's log only what is new is added; `whole`: the file is written anew. */
static void to_stick(const wchar_t *stick, const wchar_t *from, int whole)
{
  static BYTE piece[16384];
  wchar_t path[340];
  DWORD n, put;
  wsprintfW(path, L"\\%s\\%s\\%s", stick, core->stick_logs, from + ihu_wcslen(g_out) + 1);
  HANDLE a = CreateFileW(from, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, 0, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
  if (a == INVALID_HANDLE_VALUE) return;
  HANDLE b = CreateFileW(path, GENERIC_WRITE, 0, 0, whole ? CREATE_ALWAYS : OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  if (b != INVALID_HANDLE_VALUE) {
    SetFilePointer(a, (LONG)SetFilePointer(b, 0, 0, 2), 0, 0);
    while (ReadFile(a, piece, sizeof piece, &n, 0) && n && WriteFile(b, piece, n, &put, 0) && put == n) ;
    FlushFileBuffers(b);
    CloseHandle(b);
  }
  CloseHandle(a);
}

static void logs_to_stick(const wchar_t *stick)
{
  static wchar_t last[64];                             /* the stick that has the older ones already */
  wchar_t path[340];
  int same = 1;
  wsprintfW(path, L"\\%s\\%s", stick, core->stick_logs);
  if (GetFileAttributesW(path) == 0xFFFFFFFFu) return;
  for (int i = 0; i < 63 && (same = last[i] == stick[i]) && stick[i]; i++) ;
  if (!same) {
    for (int i = 0; i < 63 && (last[i] = stick[i]); i++) ;
    for (int i = 1; i <= RUNS; i++) { wsprintfW(path, L"%s\\view-%04d.log", g_out, run - i); if (run > i) to_stick(stick, path, 1); }
  }
  to_stick(stick, file, !same);
}

static DWORD stick_thread(void *unused)
{
  enum { STICK_MS = 10000 };                           /* somebody waits beside the car for his stick, and the disk is not to be kept busy */
  static WIN32_FIND_DATAW r;
  (void)unused;
  touch_stack(4);
  for (;;) {
    Sleep(STICK_MS);
    HANDLE h = FindFirstFileW(L"\\UH*", &r);
    if (h == INVALID_HANDLE_VALUE) continue;
    do if (r.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) logs_to_stick(r.cFileName); while (FindNextFileW(h, &r));
    FindClose(h);
  }
  return 0;
}

static int number_of(const wchar_t *name)              /* "view-0012.log" -> 12, anything else -1 */
{
  int n = 0;
  for (int i = 0; i < 5; i++) if (name[i] != L"view-"[i]) return -1;
  for (int i = 5; i < 9; i++) { if (name[i] < '0' || name[i] > '9') return -1; n = n * 10 + name[i] - '0'; }
  return n;
}

static void log_start(void)
{
  WIN32_FIND_DATAW r;
  int last = 0;
  lock_init(&lk);
  mem = ihu_alloc(ROOM);
  wsprintfW(g_out, L"%sout", core->data);
  CreateDirectoryW(g_out, 0);
  wsprintfW(file, L"%s\\*", g_out);
  for (int pass = 0; pass < 2; pass++) {
    HANDLE h = FindFirstFileW(file, &r);
    if (h == INVALID_HANDLE_VALUE) break;
    do {
      int n = number_of(r.cFileName);
      if (n > last) last = n;
      if (pass && (n < 0 || n <= last - RUNS) && !(r.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY)) {      /* old logs */
        wsprintfW(file, L"%s\\%s", g_out, r.cFileName);
        DeleteFileW(file);
      }
    } while (FindNextFileW(h, &r));
    FindClose(h);
  }
  run = last = last % 9999 + 1;
  wsprintfW(file, L"%s\\view-%04d.log", g_out, last);
  out = CreateFileW(file, GENERIC_WRITE, FILE_SHARE_READ, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  started = mem != 0;
  HANDLE unit = LoadLibraryW(L"coredll.dll");
  void *(*fast)(void *, const void *, size_t) = unit ? GetProcAddressW(unit, L"memcpy") : 0;
  void *(*handler)(DWORD, void *) = unit ? GetProcAddressW(unit, L"AddVectoredExceptionHandler") : 0;
  if (fast) copy_fast = fast;
  if (handler) handler(1, on_crash);
  WORD t[8] = { 0 };
  GetLocalTime(t);
  if (core->shared_logs) applog_start(L"\\HDD3", core->shared_logs, L"view");
  LOG("[log] run %d, %04d-%02d-%02d %02d:%02d:%02d by the unit's clock; the numbers in front are seconds since the unit started", last, t[0], t[1], t[3], t[4], t[5], t[6]);
}
void core_start(const core_app *app)
{
  core = app;
  log_start();
  wake = CreateEventW(0, 0, 0, 0);
  thread_start("log", log_thread, 0, 0, NORMAL);
  if (app->stick_logs) thread_start("stick", stick_thread, 0, 0, NORMAL + 1);
}

void log_sync(void)
{
  enum { MOST_MS = 1000, STEP_MS = 2 };                /* a disk that takes longer is not waited for */
  u32 to = put_at, t = GetTickCount();
  if (wake) SetEvent(wake);
  while ((int)(on_disk - to) < 0 && GetTickCount() - t < MOST_MS) Sleep(STEP_MS);
}

/* ---- small things that need the log ---- */
__attribute__((noinline)) void touch_stack(int pages)   /* one after the other, from the top: the system puts a page there only when the one above it is */
{
  enum { PAGE = 3800 };                                /* a little less than one, so that none is missed */
  while (pages-- > 0) {
    volatile char *page = __builtin_alloca(PAGE);      /* all of them go when this returns */
    page[PAGE - 1] = page[0] = 0;
  }
}

void *(*copy_fast)(void *, const void *, size_t) = memcpy;

HANDLE thread_start(const char *name, DWORD (*fn)(void *), void *arg, DWORD stack, int priority)
{
  DWORD id = 0;
  HANDLE th = CreateThread(0, stack, fn, arg, stack ? 0x10000 /* STACK_SIZE_PARAM_IS_A_RESERVATION */ : 0, &id);
  if (!th) { LOGE("[thread] %s cannot be started, error %u", name, GetLastError()); return 0; }
  static int (*set)(HANDLE, int);
  if (!set) { HANDLE unit = LoadLibraryW(L"coredll.dll"); if (unit) set = GetProcAddressW(unit, L"CeSetThreadPriority"); }
  int ok = priority != NORMAL && set ? set(th, priority) : 1;
  LOGD("[thread] %s: %x, priority %d%s", name, id, priority, ok ? "" : " refused");
  return th;
}

HANDLE dll_load(const char *name)
{
  wchar_t w[80];
  int i = 0;
  for (; name[i] && i < 79; i++) w[i] = (wchar_t)name[i];
  w[i] = 0;
  HANDLE h = LoadLibraryW(w);
  if (h) LOGD("[dll] %s loaded", name); else LOGE("[dll] %s cannot be loaded, error %u", name, GetLastError());
  return h;
}

void *dll_function(HANDLE dll, const char *name)
{
  wchar_t w[220];
  int i = 0;
  if (!dll) return 0;
  for (; name[i] && i < 219; i++) w[i] = (wchar_t)name[i];
  w[i] = 0;
  void *p = GetProcAddressW(dll, w);
  if (!p) LOGE("[dll] there is no %s", name);
  return p;
}
