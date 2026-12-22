// SPDX-License-Identifier: MIT
// Channel names bind roles only within their application GUID (SR-10).
#include "sh2/sh2/channel_binding.hpp"

#include <gtest/gtest.h>

#include <cstdint>
#include <optional>
#include <string_view>

#include "emb_util/bytes/as_bytes.hpp"
#include "sh2/shtp/advertisement.hpp"
#include "sh2/shtp/channels.hpp"

namespace {

using sh2::shtp::AdvertisedChannel;
using sh2::shtp::ChannelRole;

AdvertisedChannel channel(std::uint32_t guid, std::string_view name) {
    AdvertisedChannel advertised;
    advertised.guid = guid;
    advertised.number = 3;
    advertised.name = emb_util::as_bytes(name);
    return advertised;
}

TEST(ChannelBinding, EachRoleBindsUnderItsOwnApplication) {
    EXPECT_EQ(sh2::role_of_advertised(channel(1, "device")),
              ChannelRole::DEVICE);
    EXPECT_EQ(sh2::role_of_advertised(channel(2, "control")),
              ChannelRole::CONTROL);
    EXPECT_EQ(sh2::role_of_advertised(channel(2, "inputNormal")),
              ChannelRole::INPUT_NORMAL);
    EXPECT_EQ(sh2::role_of_advertised(channel(2, "inputWake")),
              ChannelRole::INPUT_WAKE);
    EXPECT_EQ(sh2::role_of_advertised(channel(2, "inputGyroRv")),
              ChannelRole::INPUT_GYRO_RV);
}

TEST(ChannelBinding, ASensorhubNameUnderAnotherApplicationBindsNothing) {
    // SHTP's own command channel is named "control" too.
    EXPECT_EQ(sh2::role_of_advertised(channel(0, "control")), std::nullopt);
    EXPECT_EQ(sh2::role_of_advertised(channel(1, "control")), std::nullopt);
    EXPECT_EQ(sh2::role_of_advertised(channel(0xEFBEADDE, "inputNormal")),
              std::nullopt);
    EXPECT_EQ(sh2::role_of_advertised(channel(2, "device")), std::nullopt);
}

}  // namespace
