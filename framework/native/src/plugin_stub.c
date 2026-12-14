/* Host-stub plugin shape (phase 5): proves the visibility/soname/nm
 * gates on this box. On QNX this file is replaced by the real RHMI
 * plugin C++ (gnu++98, framework libs supplied by the porter, never
 * bundled); the only exported symbol stays pluginAppInfo, matching
 * OwlDrive tools/build.sh:37-38 (-fvisibility=hidden, only
 * pluginAppInfo default) and CalgonDD native/src/bm3.cpp:577 shape.
 * The stub returns no framework object: it is a link-shape proof,
 * never staged on a car. */
#include "mdeck_logic.h"

#if defined(__GNUC__)
#define MDECK_EXPORT __attribute__((visibility("default")))
#else
#define MDECK_EXPORT
#endif

/* Hidden helper: must NOT appear in the dynamic export list. */
static int stub_connector(void) { return 264; } /* MDeckCodes */

MDECK_EXPORT void *pluginAppInfo(void) {
    /* Touch the portable logic so the nm gate also proves no undefined
     * mdeck_* project symbols (iDriveDeck build.sh bd_ gate pattern,
     * adapted to the mdeck_ prefix in QNX-PORT.md section 2). */
    static const unsigned char probe[3] = {0x19, 0x02, 0x0C};
    if (!mdeck_read_only_allowed(probe, 3)) return (void *)0;
    if (mdeck_connector_weight(stub_connector()) != 269) return (void *)0;
    return (void *)0; /* no framework object exists host-side */
}
