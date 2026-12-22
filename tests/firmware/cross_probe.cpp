// SPDX-License-Identifier: MIT
// Cross-compiles and links the public surface without an SDK library;
// the footprint gate measures this image. It is not run (AR-4).
#include <algorithm>
#include <cstdint>
#include <span>

// The probe includes the consumer umbrella.
#include "sh2/sh2.hpp"  // IWYU pragma: keep
#include "sh2/sh2/hal_transport.hpp"
#include "sh2/sh2/session.hpp"
#include "sh2/sh2/session_timing.hpp"
#include "sh2/shtp/channels.hpp"
#include "sh2/util/result.hpp"

namespace {

// final: the public non-virtual destructor is safe only while nothing derives
// from this class.
/// Idle reads must succeed (docs/usage-guide.md, Supplying a transport).
class NullTransport final : public sh2::IHalTransport {
   public:
    bool data_ready() override { return false; }

    sh2::Result<sh2::ReceivedTransfer> read_transfer(
        std::span<std::uint8_t> dst) override {
        if (dst.size() < sh2::shtp::HEADER_SIZE) {
            return sh2::Sh2Error::INVALID_ARGUMENT;
        }
        std::fill_n(dst.begin(), sh2::shtp::HEADER_SIZE, std::uint8_t{0});
        return sh2::ReceivedTransfer{.length = sh2::shtp::HEADER_SIZE};
    }

    sh2::Result<void> write_transfer(
        std::span<const std::uint8_t> /*frame*/) override {
        return sh2::Result<void>{};
    }

    std::uint64_t now_us() override { return 0; }

    void set_reset(bool /*asserted*/) override {}
};

}  // namespace

int main() {
    // Static storage is explained in tests/firmware/README.md.
    // Function-local storage avoids a global variable.
    static NullTransport transport;
    static sh2::Session session(transport, sh2::SessionTiming{});
    session.begin();
    session.service();
    return 0;
}
