// SPDX-License-Identifier: MIT
// Compiles the event handler and checks its sink signature.
#include <sh2/sh2.hpp>
#include <type_traits>
#include <variant>

namespace doc_examples {
template <typename... Values>
void use(const Values&... values);

#include "on_event.inc"

static_assert(std::is_constructible_v<sh2::reports::EventSink,
                                      decltype(&on_event), void*>);
}  // namespace doc_examples
