#pragma once

#include "core/types.hpp"
#include <memory>
#include <vector>

namespace pose3d {

class IDetector {
public:
    virtual ~IDetector() = default;

    virtual std::vector<Skeleton2D> detect(const Frame& frame) = 0;

    virtual std::vector<std::vector<Skeleton2D>> detectBatch(
        const std::vector<Frame>& frames) {
        std::vector<std::vector<Skeleton2D>> results;
        results.reserve(frames.size());
        for (const auto& frame : frames) {
            results.push_back(detect(frame));
        }
        return results;
    }

    virtual std::string name() const = 0;
};

using DetectorPtr = std::unique_ptr<IDetector>;

}  // namespace pose3d
