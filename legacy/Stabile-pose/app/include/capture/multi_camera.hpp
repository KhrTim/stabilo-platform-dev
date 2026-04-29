#pragma once

#include "core/types.hpp"
#include "interfaces/i_capture_source.hpp"
#include <opencv2/videoio.hpp>
#include <optional>
#include <vector>

namespace pose3d {

class MultiCamera : public ICaptureSource {
public:
    MultiCamera() = default;
    ~MultiCamera();

    bool open(const std::vector<int>& camera_ids, int width = 640, int height = 480, int fps = 30);
    void close() override;

    std::optional<std::vector<Frame>> capture() override;

    const std::vector<int>& getCameraIds() const override { return camera_ids_; }
    bool isOpened() const override { return !captures_.empty(); }

private:
    std::vector<int> camera_ids_;
    std::vector<cv::VideoCapture> captures_;
    int width_ = 640;
    int height_ = 480;
};

}  // namespace pose3d
