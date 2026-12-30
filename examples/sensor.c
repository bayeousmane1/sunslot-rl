/* A host-side example. A board would acquire features after sunslot_choose. */
#include <stdio.h>
#include "sunslot.h"

int main(void) {
    unsigned charge = 2;
    unsigned slot, harvest, urgent, noisy;
    int amplitude, spectrum, label;
    char heading[128];
    if (!fgets(heading, sizeof heading, stdin)) return 1;
    puts("slot,action,prediction,remaining");
    for (unsigned i = 0; i < 24; ++i) {
        if (scanf("%u,%u,%u,%u,%d,%d,%d", &slot, &harvest, &urgent, &noisy,
                  &amplitude, &spectrum, &label) != 7 || slot != i || harvest > 255 ||
            urgent > 1 || noisy > 1 || amplitude < -127 || amplitude > 127 ||
            spectrum < -127 || spectrum > 127 || (label != 0 && label != 1)) return 2;
        charge = charge + harvest > 12 ? 12 : charge + harvest;
        enum sunslot_action action = sunslot_choose(slot, charge, urgent, noisy);
        int pred = sunslot_predict(action, amplitude, spectrum, noisy);
        charge -= action == SUN_FULL ? 3u : action == SUN_TINY ? 1u : 0u;
        printf("%u,%d,%d,%u\n", slot, (int)action, pred, charge);
    }
    return 0;
}
