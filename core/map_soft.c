/* map_soft.c - see map_soft.h
 *
 * `soft.state`, changed by soft_to() only:
 *   OFF      it is not open -> FIRST; -> NEVER, if it cannot be opened, or has stopped too often
 *   FIRST    open, and it needs a whole picture -> HAS
 *   HAS      there is a picture that nobody has taken over -> TAKEN; -> HAS, with the next one
 *   TAKEN    it waits for the next one -> HAS
 *   NEVER    not tried any more before the app starts anew
 *   HAS, TAKEN -> FIRST, after a broken picture; FIRST, HAS, TAKEN -> OFF, when the stream ends. */
#include "h264.h"
#include "map_soft.h"

enum { OFF, FIRST, HAS, TAKEN, NEVER };
enum { MOST_OPENED = 4, PROVEN = 100, EACH = 900, MORE = 65536 };      /* it begins so often without having run for long; pictures until it is trusted; until the next line in the log; bytes that its memory grows by at least */
static struct {
  int state, opened;
  soft_picture p;
  u32 ts, n, sum, most;                                /* of `p`; since it was opened: pictures, and the time they took */
  u8 *in; u32 room;
} soft;
static void soft_to(int next) { soft.state = next; }
/* Should it end the program, the next start does without it (marks.c). With dim_chip it is only here where the chip cannot do it (picture_way.map_chip): then it is the second time, or the page wanted the chip */
static void trying(int on)
{
  static const wchar_t *left;                          /* the mark that is there: dim_chip may change meanwhile */
  if (!on == !left) return;
  if (on) left = dim_chip ? L"soft-try-2" : L"soft-try";
  keep_mark(left, on);
  if (!on) left = 0;
}

int soft_on(void) { return soft.state != OFF && soft.state != NEVER; }
int soft_waits(void) { return soft.state == HAS; }
const soft_picture *soft_taken(void) { soft_to(TAKEN); return &soft.p; }
u32 soft_ts(void) { return soft.ts; }
void soft_anew(void) { soft.opened = 0; }

int soft_begin(void)
{
  if (soft.state == NEVER) return 0;
  if (++soft.opened > MOST_OPENED) { LOGE("[video] the processor's decoder has stopped too often"); soft_to(NEVER); return 0; }
  trying(1);
  if (!soft_open()) { LOGE("[video] the processor's decoder cannot begin: %s", soft_said()); trying(0); soft_to(NEVER); return 0; }
  soft.n = soft.sum = soft.most = 0;
  soft_to(FIRST);
  LOG("[video] decoding on the processor");
  return 1;
}
void soft_end(void)
{
  if (!soft_on()) return;
  soft_close();
  trying(0);
  soft_to(OFF);
}
static int room_for(u32 n)
{
  if (soft.room >= n + SOFT_PADDING) return 1;
  if (soft.in) ihu_free(soft.in);
  soft.room = n + n / 2 + MORE; soft.in = ihu_alloc(soft.room);
  if (soft.in) return 1;
  LOGE("[video] no memory for a picture of %u bytes", n);
  soft.room = 0;
  return 0;
}
int soft_give(const u8 *a, u32 an, const u8 *b, u32 bn, u32 ts, u32 types)
{
  u32 n = an + bn, t = GetTickCount();
  if (soft.state == FIRST && !(types & H264_KEY)) return 1;
  if (!room_for(n)) { soft_to(FIRST); return 0; }
  if (an) copy_fast(soft.in, a, an);
  copy_fast(soft.in + an, b, bn);
  memset(soft.in + n, 0, SOFT_PADDING);
  if (soft_decode(soft.in, (int)n, &soft.p) != 1) { LOGE("[video] a broken picture of %u bytes: %s", n, soft_said()); soft_to(FIRST); return 0; }
  soft.ts = ts;
  soft_to(HAS);
  t = GetTickCount() - t;
  soft.n++; soft.sum += t; map_ms += t;
  if (t > soft.most) soft.most = t;
  if (soft.n == PROVEN) trying(0);
  if (soft.n % EACH == PROVEN) { LOG("[video] on the processor: %u pictures, %u ms each, at most %u", soft.n, soft.sum / soft.n, soft.most); soft.opened = 0; }
  return 1;
}
