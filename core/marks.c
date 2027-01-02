/* marks.c - see marks.h */
#include "marks.h"

static const wchar_t *kept(wchar_t *w, const wchar_t *name) { wsprintfW(w, L"%s%s", core->data, name); return w; }      /* from several threads: the room is the caller's */
static int there(const wchar_t *name) { wchar_t w[300]; return GetFileAttributesW(kept(w, name)) != 0xFFFFFFFFu; }
static void no_mark(const wchar_t *name) { wchar_t w[300]; DeleteFileW(kept(w, name)); }
static int leave_mark(const wchar_t *name)
{
  wchar_t w[300];
  HANDLE h = CreateFileW(kept(w, name), GENERIC_WRITE, 0, 0, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, 0);
  if (h == INVALID_HANDLE_VALUE) { LOGE("[car] %S cannot be written, error %u", name, GetLastError()); return 0; }
  CloseHandle(h);
  return 1;
}
int has_mark(const wchar_t *name) { return there(name); }
void keep_mark(const wchar_t *name, int on) { if (on) leave_mark(name); else no_mark(name); }

/* the map for the driver display: whether it was on, and whether the unit went down with it (map.c) */
void map_mark(int rate) { keep_mark(L"dim-30", rate == 30); keep_mark(L"dim-60", rate == 60); }
void map_trying(int on) { if (on) leave_mark(L"map-try"); else { no_mark(L"map-try"); no_mark(L"map-try-2"); } }
void map_asking(int on) { static int is; if (is != on) keep_mark(L"key-try", is = on); }
void marks_map(void)
{
  if (there(L"key-try")) { LOGE("[map] the last start ended while the iPhone was asked for a whole picture of the map: not asked any more"); no_mark(L"key-try"); leave_mark(L"key-bad"); }
  int rate = there(L"dim-60") ? 60 : there(L"dim-30") ? 30 : 0;
  dim_chip = there(L"map-chip");                       /* up to 0.3.0 the page had a choice, in dim-chip: not read any more */
  if (there(L"soft-try-2")) {                          /* only where the chip cannot decode it: there is nothing else to try. NOT seen in a car */
    LOGE("[map] the app has ended once more while the processor's decoder began: it is left off");
    no_mark(L"soft-try-2"); map_mark(0); dim_state = DIM_GIVEN_UP;
    return;
  }
  if (there(L"soft-try")) { LOGE("[map] the last start ended while the processor's decoder began: the unit's own is used"); no_mark(L"soft-try"); dim_chip = 1; leave_mark(L"map-chip"); }
  if (!rate) return;
  if (there(L"map-try-2") && there(L"map-try")) { LOGE("[map] twice the unit went down while the iPhone connected: it is left off"); map_trying(0); map_mark(0); dim_state = DIM_GIVEN_UP; return; }
  if (there(L"map-try")) { LOG("[map] the unit went down while the iPhone connected"); leave_mark(L"map-try-2"); no_mark(L"map-try"); }
  LOG("[map] it was on, %d a second", rate);
  map_was_on(rate);
}

enum { SETTLE_MS = 60000 };
u32 marks_trying;
int marks_size_may(void)
{
  if (there(L"full-try")) { LOG("[car] the last start ended within a minute, so the size is left alone this time"); no_mark(L"full-try"); return 0; }
  if (!leave_mark(L"full-try")) return 0;
  marks_trying = GetTickCount() | 1;                         /* perhaps one ahead of the clock */
  return 1;
}
void marks_settle(u32 now, int ends) { if (ends || (int)(now - marks_trying) > SETTLE_MS) { marks_trying = 0; no_mark(L"full-try"); } }
