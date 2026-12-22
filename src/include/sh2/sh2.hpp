// SPDX-License-Identifier: MIT
#pragma once

/// \file sh2.hpp
/// Public SH-2/SHTP headers; sh2/sh2/detail/ remains internal to Session.
/// Cargo is the payload carried by one or more SHTP transfers.

// The umbrella re-exports the public surface.
// IWYU pragma: begin_exports

/// Library errors and emb_util::Result; the headers using other emb-util
/// types include them.
#include "sh2/util/result.hpp"

/// SHTP transport: channels, header, advertisement, framing engine.
#include "sh2/shtp/advertisement.hpp"
#include "sh2/shtp/channels.hpp"
#include "sh2/shtp/engine.hpp"
#include "sh2/shtp/header.hpp"

/// Sensor reports: identifiers, decoded events, decoders, and Q handling.
#include "sh2/reports/decoders.hpp"
#include "sh2/reports/metadata_q.hpp"
#include "sh2/reports/q_override.hpp"
#include "sh2/reports/q_point.hpp"
#include "sh2/reports/report_layout.hpp"
#include "sh2/reports/report_length_table.hpp"
#include "sh2/reports/sensor_event.hpp"
#include "sh2/reports/sensor_id.hpp"
#include "sh2/reports/timestamp.hpp"

/// SH-2 session: the HAL seam, the sizing profile, the control-report types,
/// and the session itself.
#include "sh2/sh2/channel_binding.hpp"
#include "sh2/sh2/command.hpp"
#include "sh2/sh2/feature.hpp"
#include "sh2/sh2/flush.hpp"
#include "sh2/sh2/frs.hpp"
#include "sh2/sh2/hal_transport.hpp"
#include "sh2/sh2/profile.hpp"
#include "sh2/sh2/session.hpp"
#include "sh2/sh2/session_timing.hpp"

// IWYU pragma: end_exports

namespace sh2 {

/// Major version, bound to project(sh2 VERSION ...).
inline constexpr int VERSION_MAJOR = 0;
/// Minor version, bound to project(sh2 VERSION ...).
inline constexpr int VERSION_MINOR = 3;
/// Patch version, bound to project(sh2 VERSION ...).
inline constexpr int VERSION_PATCH = 0;

}  // namespace sh2
