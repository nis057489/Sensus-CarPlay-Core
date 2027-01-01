/* menu.h - the call by which the menu tells DiPO.exe what is on the screen, and what can be learnt from it. No other file knows of its queue. */
#pragma once
#include "internal.h"

enum { SAY_FAILED, SAY_DONE, SAY_NOT };
enum { NOTED_MS = 500 };                               /* after SAY_NOT: until then DiPO.exe has noted what the menu has just said */
int menu_call(const u32 *words, int n, int (*before)(void), const char *what);      /* the function's number and what it is given; see menu_say() */
int menu_say(u32 what, int (*before)(void));           /* what is on the screen. before: what has to be done right before; if it gives anything but SAY_DONE, nothing is said */
int menu_unheard(u32 noted);                           /* 1: the menu has just said something that is not noted yet */
int menu_was_last(void);                               /* 1: the last word that was said to DiPO.exe is the menu's and not ours, so it stays */
int menu_word(void);                                   /* the last word, whoever said it; -1: not known */
int menu_spoke(u32 now);                               /* 1: somebody has said something within the last 100 ms, so it may just have been noted */
int menu_ours_is_last(u32 what);                       /* the last thing in the queue is this word */
void menu_no_word(void);                               /* we have said nothing yet */
void menu_crashed(void);                               /* waits until a call that another thread of ours is in is over */
extern int menu_left;                                  /* not 0: menu_free_left() has something to do */
void menu_free_left(u32 now);                          /* a caller that was ended in its call has left DiPO.exe waiting: it is let go, once after our start */
void menu_gone(void);                                  /* DiPO.exe has ended: its queue is looked for anew */
