// SPDX-License-Identifier: MIT
// The staged package supplies every header and module to a freestanding cross
// build. The unit is compiled and not linked or run, and the fake hub is not
// part of a cross package.
#include <cstdint>
#include <span>

#include "sh2/sh2.hpp"

static_assert(sh2::VERSION_MAJOR == 0 && sh2::VERSION_MINOR == 3);

namespace {

// final: the public non-virtual destructor is safe only while nothing derives
// from this class.
class SilentTransport final : public sh2::IHalTransport {
   public:
    bool data_ready() override { return false; }

    sh2::Result<sh2::ReceivedTransfer> read_transfer(
        std::span<std::uint8_t> /*dst*/) override {
        return sh2::ReceivedTransfer{};
    }

    sh2::Result<void> write_transfer(
        std::span<const std::uint8_t> /*frame*/) override {
        return sh2::Result<void>{};
    }

    std::uint64_t now_us() override { return 0; }

    void set_reset(bool /*asserted*/) override {}
};

}  // namespace

int cross_smoke() {
    static SilentTransport transport;
    static sh2::Session session(transport, sh2::SessionTiming{});
    session.begin();
    return session.report_lengths()
                       .length_of(static_cast<std::uint8_t>(
                           sh2::reports::SensorId::ROTATION_VECTOR))
                       .value_or(0) == 14
               ? 0
               : 1;
}
