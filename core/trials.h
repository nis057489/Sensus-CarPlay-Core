/* trials.h - something new that may bring the unit down is tried, and the next start knows how that ended.
 *
 * Each has a mark, an empty file in data, from before it begins until it is over. A start that finds it knows that the last one ended in the middle of that: the first time it
 * may only have been the ignition, so it is left out once (OFF, `twice` is noted); the second time it is given up for good (`bad`).
 *   NEW     not known yet: it may be tried, with the mark
 *   PROVEN  it has gone well, in this start or an earlier one (`good`)
 *   OFF     not in this start, or never again
 * NEW -> PROVEN or OFF, PROVEN -> OFF: trial_over(), trial_off(). Any thread says what is to be written, and one thread writes it, as the disk can take half a second: trials.c's own, or the
 * caller's if he says trial_write() himself. Before anything risky is done, trial_marked() has to be 1. */
#pragma once
#include "internal.h"

enum { TRIAL_NEW, TRIAL_PROVEN, TRIAL_OFF };
typedef struct {
  const wchar_t *now, *twice, *good, *bad;
  const char *what;                                    /* for the log, behind "the last start ended while" */
  int excused;                                         /* 1: once it has gone well, a bad end says nothing against it */
  int at_once;                                         /* 1: the unit may go down right behind the mark, so the disk is not left to write it when it likes */
  volatile int state;
  volatile int wanted, marked;                         /* the mark is to be there; it is. The second one is the writer's */
  volatile int verdict;                                /* what is to be written down for the next start */
} trial;
void trial_look(trial *t);                             /* once, before anything else: what earlier starts have left */
void trial_mark(trial *t, int on);                     /* the mark is to be there, or not */
int trial_marked(const trial *t);                      /* 1: it is on the disk */
void trial_over(trial *t, int well);                   /* what came of it, for this start and all others */
void trial_off(trial *t);                              /* not in this start; the next one may try again */
void trial_write(trial *t);                            /* by the one thread that writes for this trial */

/* those of the drawing thread, which must not wait for a disk */
extern trial share_trial, lend_trial;                  /* memory shared with the graphics; the decoder's own buffers (screen.c, shared.c) */
void trials_wake(void);                                /* after any of the above for these two: the writer has something to do */
void trials_end(void);                                 /* the app ends: all is written down, or it takes too long */
