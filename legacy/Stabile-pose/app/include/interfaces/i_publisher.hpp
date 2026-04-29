#pragma once

#include "core/types.hpp"
#include <cstdint>
#include <memory>
#include <string>
#include <utility>
#include <vector>

namespace pose3d {

struct PublishData {
    int64_t timestamp_ms;
    int frame_id;
    std::vector<Skeleton3D> skeletons;
    std::vector<std::pair<int, cv::Point3f>> camera_positions;
};

class IPublisher {
public:
    virtual ~IPublisher() = default;
    virtual void publish(const PublishData& data) = 0;
    virtual std::string name() const = 0;
};

using PublisherPtr = std::unique_ptr<IPublisher>;

}  // namespace pose3d
