#pragma once

#include "core/types.hpp"
#include <memory>
#include <string>

namespace pose3d {

class IPostProcessor {
public:
    virtual ~IPostProcessor() = default;
    virtual Skeleton3D process(const Skeleton3D& skeleton) = 0;
    virtual std::string name() const = 0;
};

using PostProcessorPtr = std::unique_ptr<IPostProcessor>;

}  // namespace pose3d
