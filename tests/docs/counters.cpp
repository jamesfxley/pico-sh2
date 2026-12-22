// SPDX-License-Identifier: MIT
// Reporting every counter of a session, through the reader's own reporter.
#include <cstdint>
#include <sh2/sh2.hpp>

namespace doc_examples {
void report_counter(const char* name, std::uint32_t value);

void counters(const sh2::Session& session) {
#include "counters.inc"
}
}  // namespace doc_examples
