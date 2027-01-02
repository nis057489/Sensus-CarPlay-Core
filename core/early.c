/* early.c - see early.h
 *
 * The unit starts this app by itself. If a start took the unit down before the page is there, the next one would do the same, again and again. So it is a trial (trials.h), anew in each start. A mark for
 * a fixed time would not do: the unit may sleep again soon, when only the driver's door was opened, and the iPhone may connect at any later time. The mark is there while something of ours is new to DiPO.exe:
 *   CHANGED   it has just been written to -> RESTS, when nothing has come of it for WELL_MS
 *   RESTS     no mark: there is no iPhone, and nothing happens, for as long as it takes
 *   CONNECTS  the first iPhone comes -> OVER, when it has been connected for WELL_MS; -> CHANGED, when it has gone before that
 *   OVER      also when DiPO.exe has ended, or the app. The unit ends the app in good order when the car is turned off: seen in a car (IHU 3.0), once 16 s after the app's start */
#include "early.h"
#include "trials.h"

enum { OVER, CHANGED, RESTS, CONNECTS };
enum { WELL_MS = 10000 };                              /* in a car an adapter was connected 3.4 s after it had begun, and its map came 3 s later: by then all that was changed has been used */
static trial early_trial = { .now = L"early-try", .twice = L"early-try-2", .good = L"early-good", .bad = L"early-bad", .what = "DiPO.exe was changed before the page was there", .at_once = 1 };
static struct {
  int state;
  u32 since;                                           /* in this state; CONNECTS: since it is connected */
} early;
static void early_to(int state)
{
  early.state = state; early.since = GetTickCount();
  trial_mark(&early_trial, state == CHANGED || state == CONNECTS); trial_write(&early_trial);
}

int early_may(void)
{
  static int looked;
  if (!looked) { looked = 1; trial_look(&early_trial); }
  if (early_trial.state != TRIAL_OFF) early_to(CHANGED);
  if (trial_marked(&early_trial)) return 1;
  LOG("[car] nothing is changed before the page is there");
  early.state = OVER;
  return 0;
}
void early_look(u32 now, u32 session)
{
  int phone = session > NO_PHONE;
  if (early.state == OVER) return;
  if (phone != (early.state == CONNECTS)) { early_to(phone ? CONNECTS : CHANGED); return; }
  if (phone && session != STARTED) early.since = now;
  if (early.state == RESTS || now - early.since < WELL_MS) return;
  if (!phone) { early_to(RESTS); return; }
  trial_over(&early_trial, 1); early_to(OVER);
}
void early_gone(void)
{
  if (early.state == OVER) return;
  if (early.state == RESTS) trial_off(&early_trial); else trial_look(&early_trial);      /* as if the unit had gone down with it. The next DiPO.exe is left alone until the page is there */
  early_to(OVER);
}
void early_end(void) { if (early.state != OVER) early_to(OVER); }
