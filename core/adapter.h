/* adapter.h - one in the iPhone's place that takes the screen without being asked: an adapter for CarPlay without a cable, on an IHU 3.2. (A 3.0 has its own way with it: phone_took_it() in car30.c.)
 *
 * An iPhone waits to be asked for its screen. An adapter does not, and for DiPO.exe that is news: it has the menu switch to the car's own CarPlay page, and that ends this app. Seen in a car, with one adapter:
 *   - it takes the screen 0.1 to 0.6 seconds after it has connected (33 times), often after the word that the car has it, as an iPhone says it
 *   - at first it shows a picture of its own. When its iPhone has come it lets go of the screen, and takes it again after 0.3 to 1.2 seconds
 *   - this app was closed, and the car had the screen: it took it again after 0.5 seconds (twice)
 * The first time it does so in a car the car's own page still comes up. From then on data\adapter is there, and what follows is done. Without it nothing is: an iPhone by cable needs none of this.
 * It is no news if the screen is noted as the phone's before that: turn_ahead(). So it is, for a while, whenever one of these may come. Whether what is connected may do so is in quirks.c: QUIRK_UNASKED and QUIRK_LETS_GO. */
#pragma once
#include "car.h"

extern int adapter_wakes;                              /* 1: one is about to connect, so DiPO.exe is looked at more often; 2: adapter_beat() is wanted in each round */
void adapter_beat(u32 now, int fresh, int here);       /* after each look: fresh. here: the page wants CarPlay, and is on the screen */
int adapter_has_it(void);                              /* 1: it has taken the screen by itself, and its picture comes: the phone is not asked */
int adapter_lets_go(u32 now, int seen);                /* the screen has just been noted as the car's, and the menu has said nothing. 1: it may take it again: adapter_comes(). seen: its picture was there for a while */
int adapter_comes(void);                               /* 1: that is still waited for */
int adapter_stays(void);                               /* this app ends while its picture is shown, in the car's size: nobody would be there to note anything. 1: it keeps the screen, which is not given back then */
void adapter_returns(u32 now);                         /* this app's picture has ended, though the app has not, and the car has taken the screen: an adapter would take it again */
void adapter_waited(void);                             /* it could have taken the screen, and has not: an iPhone */
void adapter_asked(int had);                           /* the phone is asked now; had: it was not, as adapter_has_it() */
void adapter_gone(int ends);                           /* DiPO.exe has ended; ends: this app does, and its note must not stay */
