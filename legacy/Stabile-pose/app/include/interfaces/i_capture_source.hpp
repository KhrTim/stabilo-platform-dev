#pragma once

#include "core/types.hpp"
#include <optional>
#include <vector>

namespace pose3d {

/**
 * Interface for frame capture sources (live cameras or video files).
 *
 * Provides a common abstraction for MultiCamera and VideoStub,
 * allowing the Pipeline to work with either.
 */
class ICaptureSource {
public:
    virtual ~ICaptureSource() = default;

    /**
     * Capture synchronized frames from all sources.
     * @return Vector of frames or nullopt on failure
     */
    virtual std::optional<std::vector<Frame>> capture() = 0;

    /**
     * Get camera/source IDs in capture order.
     */
    virtual const std::vector<int>& getCameraIds() const = 0;

    /**
     * Check if capture source is opened and ready.
     */
    virtual bool isOpened() const = 0;

    /**
     * Close and release all resources.
     */
    virtual void close() = 0;
};

}  // namespace pose3d
