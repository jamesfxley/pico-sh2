// SPDX-License-Identifier: MIT
// The custom consumer case selects this profile through SH2_PROFILE_HEADER
// (AR-5).
#pragma once
#include <cstddef>

namespace consumer_profile {
struct Profile : ::sh2::DefaultProfile {
    static constexpr std::size_t MAX_CARGO_LEN = 512;
    static constexpr std::size_t SESSION_SIZE_CEILING = 2432;
};
}  // namespace consumer_profile

#define SH2_ACTIVE_PROFILE ::consumer_profile::Profile
