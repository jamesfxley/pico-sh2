// SPDX-License-Identifier: MIT
// The staged package supplies every header and module to a freestanding cross
// build. The unit is compiled and not linked or run, and the fake hub is not
// part of a cross package.
#include <cstdint>
#include <span>

#include "pico_sh2/pico_sh2.hpp"

static_assert(pico_sh2::VERSION_MAJOR == 0 && pico_sh2::VERSION_MINOR == 2);

namespace {

// final: the public non-virtual destructor is safe only while nothing derives
// from this class.
class SilentTransport final : public pico_sh2::IHalTransport {
   public:
    bool data_ready() override { return false; }

    pico_sh2::Result<pico_sh2::ReceivedTransfer> read_transfer(
        std::span<std::uint8_t> /*dst*/) override {
        return pico_sh2::ReceivedTransfer{};
    }

    pico_sh2::Result<void> write_transfer(
        std::span<const std::uint8_t> /*frame*/) override {
        return pico_sh2::Result<void>{};
    }

    std::uint64_t now_us() override { return 0; }

    void set_reset(bool /*asserted*/) override {}
};

}  // namespace

int cross_smoke() {
    static SilentTransport transport;
    static pico_sh2::Session session(transport, pico_sh2::SessionTiming{});
    session.begin();
    return session.report_lengths()
                       .length_of(static_cast<std::uint8_t>(
                           pico_sh2::reports::SensorId::ROTATION_VECTOR))
                       .value_or(0) == 14
               ? 0
               : 1;
}
