/* early.h - DiPO.exe is changed before the page is there, as an iPhone may connect while that is still loaded. How a start that the unit does not survive is not repeated. */
#pragma once
#include "internal.h"
int early_may(void);                                   /* right before the first change, without the page: 1: go on, and the mark is on the disk; 0: wait for the page */
void early_look(u32 now, u32 session);                 /* after each look at DiPO.exe */
void early_gone(void);                                 /* DiPO.exe has ended */
void early_end(void);                                  /* the app ends in good order */
