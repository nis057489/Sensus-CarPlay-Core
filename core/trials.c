/* trials.c - see trials.h */
#include "trials.h"

enum { NOTHING, WELL, BADLY };                         /* trial.verdict */

void trial_look(trial *t)
{
  int good = has_mark(t->good);
  if (has_mark(t->now)) {
    keep_mark(t->now, 0);
    if (!good || !t->excused) {
      int twice = has_mark(t->twice);
      LOGE("[trial] the last start ended while %s: %s", t->what, twice ? "for the second time, not any more" : "not this time");
      keep_mark(t->twice, !twice);
      if (twice) keep_mark(t->bad, 1);
      t->state = TRIAL_OFF;
      return;
    }
  }
  t->state = has_mark(t->bad) ? TRIAL_OFF : good ? TRIAL_PROVEN : TRIAL_NEW;
}
void trial_mark(trial *t, int on) { t->wanted = on; }
int trial_marked(const trial *t) { return t->wanted && t->marked; }
void trial_over(trial *t, int well) { t->state = well ? TRIAL_PROVEN : TRIAL_OFF; t->verdict = well ? WELL : BADLY; t->wanted = 0; }
void trial_off(trial *t) { t->state = TRIAL_OFF; t->wanted = 0; }

void trial_write(trial *t)
{
  int is = __atomic_exchange_n(&t->verdict, NOTHING, __ATOMIC_SEQ_CST), on = t->wanted;
  if (is) { keep_mark(t->good, is == WELL); keep_mark(t->bad, is == BADLY); }
  if (is == WELL) keep_mark(t->twice, 0);
  if (on == t->marked) return;
  keep_mark(t->now, on);
  if (on && t->at_once) flush_mark(t->now);
  int there = on && has_mark(t->now);
  if (on && !there) { LOGE("[trial] without its mark it is not tried that %s", t->what); trial_off(t); }
  t->marked = there;
}

/* ---- the drawing thread's ---- */
trial share_trial = { .now = L"share-try", .twice = L"share-try-2", .good = L"share-good", .bad = L"share-bad", .what = "shared memory was new to the graphics" };
trial lend_trial = { .now = L"direct-try", .twice = L"direct-try-2", .good = L"direct-good", .bad = L"direct-bad", .what = "the decoder's own memory was new to the graphics" };
static HANDLE work;
static int nothing_left(void) { return !share_trial.verdict && !lend_trial.verdict && share_trial.wanted == share_trial.marked && lend_trial.wanted == lend_trial.marked; }

static DWORD writer(void *unused)
{
  (void)unused;
  for (;;) {
    WaitForSingleObject(work, 0xFFFFFFFFu);            /* idle: trials_wake() ends it */
    trial_write(&share_trial); trial_write(&lend_trial);
  }
  return 0;
}
void trials_wake(void)
{
  enum { PRIORITY = 251 };                             /* as any thread */
  if (!work) {
    if (!(work = CreateEventW(0, 0, 0, 0)) || !thread_start("marks", writer, 0, 0, PRIORITY)) { LOGE("[trial] nobody can write the marks: nothing new is tried"); return; }
  }
  SetEvent(work);
}
void trials_end(void)
{
  enum { MOST_MS = 1000, STEP_MS = 5 };                /* a disk that takes longer is not waited for: the next start leaves it out once then */
  if (!work || nothing_left()) return;
  SetEvent(work);
  for (u32 t = GetTickCount(); !nothing_left() && GetTickCount() - t < MOST_MS; ) Sleep(STEP_MS);
}
