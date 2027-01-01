/* dipo.c - the unit's DiPO.exe. It is always loaded at 0x10000.
 *
 * All places and names were read out of the programs of an IHU 3.2, and of a 3.0. Before anything is written, the code of the running DiPO.exe is compared with
 * those by a checksum; with one that is not in BUILDS, nothing is done. */
#include "car.h"
#include "other.h"

static const car_places BUILDS[] = {
  { 0x4971FD1F, 0xC2ADC, 0xD038C, 0xD0390, 0xD0398, 0xD03A8, 0xD03AC, 0xD03B9, 0xD03BC, 0xD03ED, 0xBF124, 0x3C, 0x2C, 6, 3, 60, &car_32 },
  { 0x0F5D5C05, 0xC2ACC, 0xD037C, 0xD0380, 0xD0388, 0xD0398, 0xD039C, 0xD03A9, 0xD03AC, 0xD03DD, 0xBF124, 0x3C, 0x2C, 6, 3, 60, &car_32 },      /* found by zengchao0215 (Lysview, pull request 2); ui is from its table of imports, where it did not move with the others */
  { 0xD9E75D0D, 0xBBA60, 0xC9150, 0xC9154, 0xC915C, 0xC916C, 0xC9170, 0xC917D, 0xC9180, 0xC91B1, 0, 0x34, 0x24, 4, 2, 30, &car_30 },      /* an IHU 3.0, found by kaamo5 */
  { 0x08B3C81F, 0xBBA60, 0xC9150, 0xC9154, 0xC915C, 0xC916C, 0xC9170, 0xC917D, 0xC9180, 0xC91B1, 0, 0x34, 0x24, 4, 2, 30, &car_30 },      /* that of 1 July 2018: mazzarin compared both, function by function, and each of these is at the same place (Stormbreaker 0.1.16, PORT-IHU30.md) */
};
const car_places *dipo_at = BUILDS;                          /* a 3.2 until it is known */
int dipo_map;
struct dipo_state dipo;

/* ---- its memory ---- */
static HANDLE process;
static u32 process_id;
u32 dipo_number(void) { return process_id; }
static HANDLE (*open_process)(DWORD, BOOL, DWORD);
static BOOL (*read_memory)(HANDLE, const void *, void *, DWORD, DWORD *), (*write_memory)(HANDLE, void *, const void *, DWORD, DWORD *);

int dipo_peek(u32 at, void *to, u32 n)
{
  DWORD got = 0;
  return read_memory(process, (const void *)at, to, n, &got) && got == n;
}
u32 dipo_word(u32 at) { u32 v = 0; return dipo_peek(at, &v, 4) ? v : 0; }
int dipo_poke(u32 at, const void *from, u32 n)
{
  DWORD put = 0;
  if (write_memory(process, (void *)at, from, n, &put) && put == n) return 1;
  LOGE("[car] writing %u bytes at %x failed, error %u", n, at, GetLastError());
  return 0;
}
int dipo_poke_word(u32 at, u32 v) { return dipo_poke(at, &v, 4); }
HANDLE dipo_process(void) { return process; }

/* ---- which programs run ---- */
typedef struct { DWORD size, usage, id, heap, module, threads, parent; LONG priority; DWORD flags; wchar_t exe[260]; DWORD base, key; } process_entry;

int dipo_rival;
u32 dipo_programs(void)
{
  static HANDLE (*snapshot)(DWORD, DWORD);
  static BOOL (*done)(HANDLE), (*first)(HANDLE, void *), (*next)(HANDLE, void *);
  static process_entry p;
  static struct { u32 id; int there; wchar_t exe[32]; } have[96];
  static int n, before;
  static const wchar_t name[] = L"dipo.exe", other[] = L"lysview.exe";
  u32 id = 0;
  int i;
  if (!snapshot) {
    HANDLE t = dll_load("toolhelp.dll"), core = dll_load("coredll.dll");
    open_process = dll_function(core, "OpenProcess"); read_memory = dll_function(core, "ReadProcessMemory"); write_memory = dll_function(core, "WriteProcessMemory");
    done = dll_function(t, "CloseToolhelp32Snapshot"); first = dll_function(t, "Process32First"); next = dll_function(t, "Process32Next");
    snapshot = dll_function(t, "CreateToolhelp32Snapshot");
  }
  if (!snapshot || !done || !first || !next || !open_process || !read_memory || !write_memory) return 0;
  HANDLE h = snapshot(2 | 0x40000000, 0);              /* programs, without their heaps */
  if (h == INVALID_HANDLE_VALUE) return 0;
  for (i = 0; i < n; i++) have[i].there = 0;
  dipo_rival = 0;
  p.size = sizeof p;
  for (int ok = first(h, &p); ok; ok = next(h, &p)) {
    for (i = 0; name[i] && (p.exe[i] | 32) == (name[i] | 32); i++) ;
    if (!name[i] && !p.exe[i]) id = p.id;
    for (i = 0; other[i] && (p.exe[i] | 32) == (other[i] | 32); i++) ;
    if (!other[i] && !p.exe[i]) dipo_rival = 1;
    for (i = 0; i < n && have[i].id != p.id; i++) ;
    if (i == 96) continue;
    if (i == n) {
      n++; have[i].id = p.id;
      for (int k = 0; k < 32; k++) if (!(have[i].exe[k] = k < 31 ? p.exe[k] : 0)) break;
      if (before) LOG("[unit] %S has started", have[i].exe);
    }
    have[i].there = 1;
  }
  done(h);
  for (i = 0; i < n; ) if (have[i].there) i++; else { LOG("[unit] %S has ended", have[i].exe); have[i] = have[--n]; }
  before = 1;
  return id;
}


int dipo_alone(void)
{
  static HANDLE mine;
  if (mine) return 1;
  HANDLE unit = LoadLibraryW(L"coredll.dll");          /* asked for by name: no app that ran in a car has needed it, and an app that needs what is not there does not start */
  void (*clear)(DWORD) = unit ? GetProcAddressW(unit, L"SetLastError") : 0;
  if (!clear) return 1;                                /* an old 183 would look like another app */
  clear(0);
  HANDLE h = CreateMutexW(0, 0, L"CarPlayCoreOwner");
  if (h && GetLastError() == 183) { CloseHandle(h); return 0; }
  mine = h;
  return 1;
}

/* ---- which build it is ---- */
enum { PART = 1024 };
static u32 part[PART];                                 /* of the code; for the two below */
static int unread;                                     /* so often in a row: the log has the first one only, as find() tries again and again */
static int cannot_read(u32 at) { if (!unread++) LOGE("[car] DiPO.exe cannot be read at %x, error %u", at, GetLastError()); return 0; }
int dipo_checksum(u32 at, u32 bytes, u32 *sum)              /* FNV-1a over 32-bit words. 0: it cannot be read */
{
  *sum = SUM_BEGIN;
  for (u32 n; bytes; at += n, bytes -= n) {
    n = bytes < sizeof part ? bytes : sizeof part;
    if (!dipo_peek(at, part, n)) return cannot_read(at);
    for (u32 i = 0; i < n / 4; i++) *sum = sum_add(*sum, part[i]);
  }
  return 1;
}

/* Which build runs, by the checksum of its code. That does not say whether our places are right for it. But its code has the address of each of
 * them, as whole words, wherever it uses one (4 to 19 times each in 4971FD1F). So a build of which one is not there is left alone too. */
static int known(int may_under)
{
  u32 sum, seen[PLACES] = { 0 };
  const car_places *b = BUILDS, *end = BUILDS + sizeof BUILDS / sizeof *BUILDS;
  if (!dipo_checksum(CODE, CODE_BYTES, &sum)) return LINK_CLOSED;
  carplay_sum = sum;
  while (b < end && b->sum != sum) b++;
  if (b == end) { LOGE("[car] this DiPO.exe is another one: %x. Nothing is changed", sum); other_read(BUILDS, end - BUILDS); return LINK_OTHER; }
  for (u32 at = CODE; at < CODE + CODE_BYTES; at += sizeof part) {
    if (!dipo_peek(at, part, sizeof part)) { cannot_read(at); return LINK_CLOSED; }
    for (int i = 0; i < PART; i++) for (int k = 0; k < PLACES; k++) seen[k] += part[i] == (&b->status)[k];
  }
  unread = 0;
  LOG("[car] this DiPO.exe is %x; its code has our places %u %u %u %u %u %u %u %u %u times", sum, seen[0], seen[1], seen[2], seen[3], seen[4], seen[5], seen[6], seen[7], seen[8]);
  for (int k = 0; k < PLACES; k++) if (!seen[k]) { LOGE("[car] it does not use %x. Nothing is changed", (&b->status)[k]); return LINK_OTHER; }
  const picture_way *way = b->kind->way;
  LOG("[car] an %s", b->kind->name);
  if (way->under && !may_under) { LOGE("[car] its picture lies under the window, and this app's page is not made for that. Nothing is changed"); return LINK_OTHER; }
  dipo_at = b; dipo_map = b->ui || b->kind->maps; carplay_plane = way->under; tracing = way->traced;
  return LINK_READY;
}

int dipo_open(u32 id, int may_under)
{
  process_id = id;
  process = open_process(0, 0, id);
  if (!process) process = open_process(0x1F0FFF, 0, id);
  LOG("[car] DiPO.exe is process %x, handle %x, error %u", id, (u32)process, process ? 0 : GetLastError());
  int is = process ? known(may_under) : LINK_CLOSED;
  if (process && is == LINK_CLOSED) { CloseHandle(process); process = 0; }      /* it is tried again, see find() */
  return is;
}

/* ---- what is noted there ---- */
int dipo_read(void)
{
  u32 client;
  u8 stream = 0;
  if (!dipo_peek(dipo_at->client, &client, 4)) return 0;
  dipo.client = client; dipo.settings = client ? dipo_word(client + dipo_at->settings) : 0; dipo.told = dipo_at->kind->told(client);
  if (dipo.settings) dipo.settings += 0x60;
  dipo.screen = dipo_word(dipo_at->screen); dipo.input = dipo_word(dipo_at->input);
  dipo.session = dipo_word(dipo_at->session);
  dipo_peek(dipo_at->stream, &stream, 1); dipo.stream = stream;
  return 1;
}
