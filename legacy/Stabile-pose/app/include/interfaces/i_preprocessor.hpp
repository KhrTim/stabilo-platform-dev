#pragma once

#include "core/types.hpp"
#include <memory>
#include <string>

namespace pose3d {

class IPreProcessor {
public:
    virtual ~IPreProcessor() = default;
    virtual Frame process(const Frame& frame) = 0;
    virtual std::string name() const = 0;
};

using PreProcessorPtr = std::unique_ptr<IPreProcessor>;

}  // namespace pose3d
