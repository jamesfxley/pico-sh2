// SPDX-License-Identifier: MIT
// Compiles channel seeding with the guide's transport and timing.
#include <sh2/sh2.hpp>

namespace doc_examples {
void channel_map(sh2::IHalTransport& transport,
                 const sh2::SessionTiming& timing) {
#include "channel_map.inc"
    session.begin();
}
}  // namespace doc_examples
