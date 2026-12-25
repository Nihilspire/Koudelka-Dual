/* Xenogears Dual's movie detector (0.37), compiled into the core with libpcsxcore's headers.
 * ADDED to pcsx_rearmed c881679 on 2026-11-16. GPL-2.0, as the core is.
 * The frontend shows story FMVs at 4:3 even with widescreen on; they play inside the field program, so it watches
 * the MDEC instead: this is the cycle the MDEC's last output DMA was scheduled at (the core's own CD code uses the
 * same field to tell that a movie is running). */
#include "r3000a.h"
#include "psxevents.h"
#include "dual_ws.h"

uint32_t dual_mdec_cycle(void)
{
   return psxRegs.intCycle[PSXINT_MDECOUTDMA].sCycle;
}
